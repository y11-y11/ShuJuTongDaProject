FROM elasticsearch:8.15.3

# 安装 IK 中文分词插件（版本需与 ES 严格一致）
RUN bin/elasticsearch-plugin install --batch \
    https://get.infini.cloud/elasticsearch/analysis-ik/8.15.3
