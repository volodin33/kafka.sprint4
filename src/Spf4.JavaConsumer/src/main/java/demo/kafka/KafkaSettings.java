package demo.kafka;

import org.apache.kafka.clients.consumer.ConsumerConfig;
import org.apache.kafka.common.serialization.StringDeserializer;

import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.util.Arrays;
import java.util.List;
import java.util.Properties;

public record KafkaSettings(String bootstrapServers, String groupId, List<String> topics) {
    public KafkaSettings {
        bootstrapServers = requireText(bootstrapServers, "kafka.bootstrap-servers");
        groupId = requireText(groupId, "kafka.group-id");
        if (topics == null || topics.size() != 2) {
            throw new IllegalArgumentException("kafka.topics must contain two topic names");
        }
        topics = topics.stream().map(topic -> requireText(topic, "kafka.topics")).toList();
        if (topics.stream().distinct().count() != topics.size()) {
            throw new IllegalArgumentException("kafka.topics must be distinct");
        }
    }

    public static KafkaSettings load() {
        Properties properties = new Properties();
        try (InputStream input = KafkaSettings.class.getResourceAsStream("/application.properties")) {
            if (input == null) {
                throw new IllegalStateException("application.properties is missing");
            }
            properties.load(input);
        } catch (IOException exception) {
            throw new UncheckedIOException("Cannot read application.properties", exception);
        }

        return new KafkaSettings(
                properties.getProperty("kafka.bootstrap-servers"),
                properties.getProperty("kafka.group-id"),
                Arrays.asList(properties.getProperty("kafka.topics", "").split(",")));
    }

    public Properties consumerProperties() {
        Properties properties = new Properties();
        properties.put(ConsumerConfig.BOOTSTRAP_SERVERS_CONFIG, bootstrapServers);
        properties.put(ConsumerConfig.GROUP_ID_CONFIG, groupId);
        properties.put(ConsumerConfig.KEY_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        properties.put(ConsumerConfig.VALUE_DESERIALIZER_CLASS_CONFIG, StringDeserializer.class.getName());
        properties.put(ConsumerConfig.AUTO_OFFSET_RESET_CONFIG, "earliest");
        properties.put(ConsumerConfig.ENABLE_AUTO_COMMIT_CONFIG, "true");
        return properties;
    }

    private static String requireText(String value, String name) {
        if (value == null || value.isBlank()) {
            throw new IllegalArgumentException(name + " is required");
        }
        return value.trim();
    }
}
