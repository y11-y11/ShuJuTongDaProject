"""元数据知识库构建（对应 TDD §8.3 / 开发文档阶段 4，make build-meta）。

流程：
  1. 读取 conf/meta_config.yaml
  2. 写入 MySQL：table_info / column_info / metric_info / column_metric
  3. 字段/指标 name+alias+description 经独立 Embedding 服务向量化后写 Qdrant
     （集合：data-agent-column / data-agent-metric）
  4. 字段取值写 Elasticsearch（索引：data-agent-value，ik 分词）

依赖：MySQL 必选；Embedding / Qdrant / Elasticsearch 为可选，未启动时对应部分报错跳过，
MySQL 落库不受影响。

用法：python -m app.scripts.build_meta
"""
import asyncio
import hashlib
from uuid import uuid4

import yaml
from pydantic import BaseModel, Field
from sqlalchemy import delete

from app.clients.elasticsearch import TEXT_MAPPINGS, VALUE_MAPPINGS, ElasticsearchStore
from app.clients.embedding import EmbeddingClient
from app.clients.qdrant import QdrantStore
from app.core.config import BASE_DIR, settings
from app.core.database import async_session_factory
from app.models import ColumnInfo, ColumnMetric, MetricInfo, TableInfo

META_CONFIG_PATH = BASE_DIR / "conf" / "meta_config.yaml"

COLUMN_COLLECTION = "data-agent-column"  # Qdrant 字段向量集合
METRIC_COLLECTION = "data-agent-metric"  # Qdrant 指标向量集合

VALUE_INDEX = "data-agent-value"              # ES 取值全文索引
COLUMN_FULLTEXT_INDEX = "data-agent-column"   # ES 字段全文索引（供混合检索）
METRIC_FULLTEXT_INDEX = "data-agent-metric"   # ES 指标全文索引（供混合检索）


# ---- meta_config.yaml 结构定义 ----
class ColumnConfig(BaseModel):
    name: str
    type: str | None = None
    alias: str | None = None
    description: str | None = None
    is_primary_key: bool = False
    is_foreign_key: bool = False
    ref_table: str | None = None
    ref_column: str | None = None
    values: list[str | int] = Field(default_factory=list)  # 需同步到 ES 的取值


class TableConfig(BaseModel):
    name: str
    alias: str | None = None
    description: str | None = None
    is_dimension: bool = False
    columns: list[ColumnConfig] = Field(default_factory=list)


class MetricConfig(BaseModel):
    name: str
    alias: str | None = None
    description: str | None = None
    calculation: str | None = None
    filter_condition: str | None = None
    time_range: str | None = None
    columns: list[str] = Field(default_factory=list)  # 相关字段，格式 "表名.字段名"


class MetaConfig(BaseModel):
    database: str = "data_agent_dw"
    tables: list[TableConfig] = Field(default_factory=list)
    metrics: list[MetricConfig] = Field(default_factory=list)


def load_meta_config() -> MetaConfig:
    raw = yaml.safe_load(META_CONFIG_PATH.read_text(encoding="utf-8")) or {}
    return MetaConfig.model_validate(raw)


def _vector_text(*parts: str | None) -> str:
    """拼接用于向量化的文本（name / alias / description）。"""
    return " ".join(p.strip() for p in parts if p and p.strip())


def _column_description(c: ColumnConfig) -> str | None:
    """字段描述（含取值枚举，供 LLM 生成正确的过滤条件）。"""
    desc = c.description
    if c.values:
        vals = "、".join(str(v) for v in c.values)
        desc = f"{desc}（取值：{vals}）" if desc else f"取值：{vals}"
    return desc


async def build_mysql(cfg: MetaConfig) -> dict:
    """写入 MySQL 元数据表，返回后续向量/全文所需的中间结构。"""
    columns_out: list[dict] = []
    metrics_out: list[dict] = []
    values_out: list[dict] = []

    async with async_session_factory() as session:
        # 清空重建（离线构建，幂等）；无 DB 级外键约束，先删子表
        for model in (ColumnMetric, MetricInfo, ColumnInfo, TableInfo):
            await session.execute(delete(model))

        # 1) 表
        table_objs: dict[str, TableInfo] = {}
        for t in cfg.tables:
            ti = TableInfo(
                db_name=cfg.database, table_name=t.name, table_alias=t.alias,
                description=t.description, is_dimension=t.is_dimension,
            )
            session.add(ti)
            table_objs[t.name] = ti
        await session.flush()  # 触发 id 生成

        # 2) 字段
        column_objs: dict[tuple[str, str], ColumnInfo] = {}
        for t in cfg.tables:
            for c in t.columns:
                ci = ColumnInfo(
                    table_id=table_objs[t.name].id, column_name=c.name, column_type=c.type,
                    column_alias=c.alias, description=_column_description(c),
                    is_primary_key=c.is_primary_key, is_foreign_key=c.is_foreign_key,
                )
                session.add(ci)
                column_objs[(t.name, c.name)] = ci
        await session.flush()

        # 3) 回填外键引用（ref_table / ref_column → ref_table_id / ref_column_id）
        for t in cfg.tables:
            for c in t.columns:
                if c.ref_table and c.ref_column:
                    ci = column_objs[(t.name, c.name)]
                    ci.ref_table_id = table_objs[c.ref_table].id if c.ref_table in table_objs else None
                    ref = column_objs.get((c.ref_table, c.ref_column))
                    ci.ref_column_id = ref.id if ref else None

        # 4) 指标 + 字段-指标关联
        for m in cfg.metrics:
            mi = MetricInfo(
                metric_name=m.name, metric_alias=m.alias, description=m.description,
                calculation=m.calculation, filter_condition=m.filter_condition, time_range=m.time_range,
            )
            session.add(mi)
            await session.flush()

            rel_ids: list[str] = []
            for ref in m.columns:
                table, _, col = ref.partition(".")
                ci = column_objs.get((table, col))
                if ci is not None:
                    rel_ids.append(ci.id)
                    session.add(ColumnMetric(column_id=ci.id, metric_id=mi.id))
            mi.relevant_columns = ",".join(rel_ids)

            metrics_out.append({
                "metric_id": mi.id, "name": m.name, "alias": m.alias,
                "description": m.description, "calculation": m.calculation,
                "text": _vector_text(m.alias, m.description, m.name),
            })

        await session.commit()

    # 5) 收集字段向量文本与取值（供 Qdrant / ES）
    for t in cfg.tables:
        for c in t.columns:
            ci = column_objs[(t.name, c.name)]
            columns_out.append({
                "column_id": ci.id, "table_id": table_objs[t.name].id,
                "table_name": t.name, "column_name": c.name,
                "alias": c.alias, "description": c.description,
                "text": _vector_text(c.alias, c.description, c.name),
            })
            for v in c.values:
                values_out.append({
                    "value": str(v), "column_id": ci.id, "column_name": c.name,
                    "table_id": table_objs[t.name].id, "table_name": t.name, "db_name": cfg.database,
                })

    return {"columns": columns_out, "metrics": metrics_out, "values": values_out}


async def build_qdrant(columns: list[dict], metrics: list[dict]) -> None:
    """字段/指标向量化后写 Qdrant。"""
    embedder = EmbeddingClient()
    store = QdrantStore()
    try:
        size = settings.qdrant.embedding_size
        await store.ensure_collection(COLUMN_COLLECTION, size)
        await store.ensure_collection(METRIC_COLLECTION, size)

        if columns:
            vectors = await embedder.embed([c["text"] for c in columns])
            await store.upsert(
                COLUMN_COLLECTION,
                ids=[str(uuid4()) for _ in columns],
                vectors=vectors,
                payloads=[{k: v for k, v in c.items() if k != "text"} for c in columns],
            )

        if metrics:
            vectors = await embedder.embed([m["text"] for m in metrics])
            await store.upsert(
                METRIC_COLLECTION,
                ids=[str(uuid4()) for _ in metrics],
                vectors=vectors,
                payloads=[{k: v for k, v in m.items() if k != "text"} for m in metrics],
            )
    finally:
        await store.close()


async def build_es(columns: list[dict], metrics: list[dict], values: list[dict]) -> None:
    """字段取值 + 字段/指标全文 写 Elasticsearch（供混合检索的全文路径）。"""
    store = ElasticsearchStore()
    try:
        if values:
            await store.ensure_index(index=VALUE_INDEX, mappings=VALUE_MAPPINGS)
            await store.index_docs([
                {"_id": hashlib.md5(f"{v['column_id']}:{v['value']}".encode("utf-8")).hexdigest(), "_source": v}
                for v in values
            ], index=VALUE_INDEX)

        if columns:
            await store.ensure_index(index=COLUMN_FULLTEXT_INDEX, mappings=TEXT_MAPPINGS)
            await store.index_docs([
                {"_id": c["column_id"], "_source": c} for c in columns
            ], index=COLUMN_FULLTEXT_INDEX)

        if metrics:
            await store.ensure_index(index=METRIC_FULLTEXT_INDEX, mappings=TEXT_MAPPINGS)
            await store.index_docs([
                {"_id": m["metric_id"], "_source": m} for m in metrics
            ], index=METRIC_FULLTEXT_INDEX)
    finally:
        await store.close()


async def main() -> None:
    cfg = load_meta_config()
    print(f"读取 meta_config：{len(cfg.tables)} 表 / {len(cfg.metrics)} 指标")

    built = await build_mysql(cfg)
    print(
        f"MySQL 落库：{len(cfg.tables)} 表 / {len(built['columns'])} 字段 / "
        f"{len(cfg.metrics)} 指标 / {len(built['values'])} 条取值"
    )

    try:
        await build_qdrant(built["columns"], built["metrics"])
        print("Qdrant：字段/指标向量索引已建立")
    except Exception as e:  # noqa: BLE001 - 离线构建，外部依赖不可用时仅报告跳过
        print(f"[跳过] Qdrant 向量写入失败（服务不可用）：{e}")

    try:
        await build_es(built["columns"], built["metrics"], built["values"])
        print(
            f"Elasticsearch：{len(built['values'])} 条取值 + {len(built['columns'])} 字段 "
            f"+ {len(built['metrics'])} 指标全文索引已建立"
        )
    except Exception as e:  # noqa: BLE001
        print(f"[跳过] Elasticsearch 全文索引失败（服务不可用）：{e}")

    print("构建完成")


if __name__ == "__main__":
    asyncio.run(main())
