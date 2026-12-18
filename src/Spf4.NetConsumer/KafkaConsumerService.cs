using System.Text.Json;
using Confluent.Kafka;
using Microsoft.Extensions.Hosting;
using Microsoft.Extensions.Logging;
using Microsoft.Extensions.Options;

namespace Spf4.NetConsumer;

public sealed class KafkaConsumerService(
    IOptions<KafkaOptions> options,
    ILogger<KafkaConsumerService> logger) : BackgroundService
{
    private static readonly JsonSerializerOptions JsonOutputOptions = new() { WriteIndented = true };

    private readonly KafkaOptions _options = options.Value;

    protected override async Task ExecuteAsync(CancellationToken stoppingToken)
    {
        await Task.Yield();

        var config = new ConsumerConfig
        {
            BootstrapServers = _options.BootstrapServers,
            GroupId = _options.GroupId,
            AutoOffsetReset = AutoOffsetReset.Earliest,
            EnableAutoCommit = false,
            EnableAutoOffsetStore = false
        };

        using var consumer = new ConsumerBuilder<string, string>(config)
            .SetErrorHandler((_, error) => logger.LogError(
                "Kafka client error {Code}: {Reason}", error.Code, error.Reason))
            .Build();

        try
        {
            consumer.Subscribe(_options.Topics);
            logger.LogInformation("Consumer {GroupId} subscribed to {Topics}.", _options.GroupId, _options.Topics);

            while (!stoppingToken.IsCancellationRequested)
            {
                ConsumeResult<string, string> result;
                try
                {
                    result = consumer.Consume(stoppingToken);
                }
                catch (OperationCanceledException) when (stoppingToken.IsCancellationRequested)
                {
                    break;
                }
                catch (ConsumeException exception)
                {
                    logger.LogError("Kafka consume error {Code}: {Reason}.",
                        exception.Error.Code, exception.Error.Reason);
                    throw;
                }

                try
                {
                    using var json = JsonDocument.Parse(result.Message.Value ?? "null");
                    Console.WriteLine($"{result.Topic}: {JsonSerializer.Serialize(json.RootElement, JsonOutputOptions)}");
                    consumer.Commit(result);
                }
                catch (Exception exception) when (exception is IOException or JsonException or KafkaException)
                {
                    logger.LogError(exception,
                        "Failed to process {Topic} p={Partition} offset={Offset}.",
                        result.Topic, result.Partition.Value, result.Offset.Value);
                    throw;
                }
            }
        }
        finally
        {
            consumer.Close();
        }
    }
}
