# syntax=docker/dockerfile:1

FROM quay.io/debezium/connect:3.4.3.Final@sha256:4f807bd409b47268077e1142524f368db170560d5caceaee48a6a7a7fd288570
LABEL org.opencontainers.image.source="https://github.com/volodin33/Kafka-sprint4"
WORKDIR /kafka
RUN curl -fsSL https://github.com/prometheus/jmx_exporter/releases/download/1.5.0/jmx_prometheus_javaagent-1.5.0.jar -o /kafka/libs/jmx_prometheus_javaagent-1.5.0.jar \
    && printf '%s  %s\n' '0315f3f657876302c6205a98d4036ec775dca529c5d0419ca60ee669c688239f' '/kafka/libs/jmx_prometheus_javaagent-1.5.0.jar' | sha256sum -c -
USER kafka
EXPOSE 8083 9404
