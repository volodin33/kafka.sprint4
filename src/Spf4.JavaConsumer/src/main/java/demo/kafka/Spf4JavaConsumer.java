package demo.kafka;

import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.apache.kafka.clients.consumer.ConsumerRecords;
import org.apache.kafka.clients.consumer.KafkaConsumer;
import org.apache.kafka.common.errors.WakeupException;

import java.io.UncheckedIOException;
import java.time.Duration;

public final class Spf4JavaConsumer {
    private static final ObjectMapper OBJECT_MAPPER = new ObjectMapper();
    private static final long SHUTDOWN_TIMEOUT_MILLIS = 10_000;

    private Spf4JavaConsumer() {
    }

    public static void main(String[] args) {
        KafkaSettings settings = KafkaSettings.load();
        Thread consumerThread = Thread.currentThread();
        try (KafkaConsumer<String, String> consumer = new KafkaConsumer<>(settings.consumerProperties())) {
            Runtime.getRuntime().addShutdownHook(new Thread(() -> {
                consumer.wakeup();
                try {
                    consumerThread.join(SHUTDOWN_TIMEOUT_MILLIS);
                } catch (InterruptedException exception) {
                    Thread.currentThread().interrupt();
                }
            }, "kafka-shutdown"));
            consumer.subscribe(settings.topics());
            consume(consumer);
        } catch (WakeupException ignored) {
        }
    }

    private static void consume(KafkaConsumer<String, String> consumer) {
        while (true) {
            ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(500));
            for (ConsumerRecord<String, String> record : records) {
                try {
                    System.out.printf("%s: %s%n", record.topic(), formatJson(record.value()));
                } catch (JsonProcessingException exception) {
                    throw new UncheckedIOException(
                            "Cannot process message from " + record.topic()
                                    + " partition " + record.partition() + " offset " + record.offset(),
                            exception);
                }
            }
        }
    }

    private static String formatJson(String value) throws JsonProcessingException {
        return OBJECT_MAPPER.writerWithDefaultPrettyPrinter()
                .writeValueAsString(OBJECT_MAPPER.readTree(value == null ? "null" : value));
    }
}
