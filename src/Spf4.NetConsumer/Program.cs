using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Spf4.NetConsumer;

var builder = Host.CreateApplicationBuilder(new HostApplicationBuilderSettings
{
    Args = args,
    ContentRootPath = AppContext.BaseDirectory
});

builder.Services
    .AddOptions<KafkaOptions>()
    .Bind(builder.Configuration.GetSection(KafkaOptions.SectionName))
    .Validate(options => !string.IsNullOrWhiteSpace(options.BootstrapServers),
        "Kafka:BootstrapServers is required.")
    .Validate(options => !string.IsNullOrWhiteSpace(options.GroupId),
        "Kafka:GroupId is required.")
    .Validate(options => options.Topics is { Length: 2 } && options.Topics.All(topic => !string.IsNullOrWhiteSpace(topic)),
        "Kafka:Topics must contain two non-empty topic names.")
    .Validate(options => options.Topics is { Length: > 0 }
        && options.Topics.Distinct(StringComparer.Ordinal).Count() == options.Topics.Length,
        "Kafka:Topics must be distinct.")
    .ValidateOnStart();

builder.Services.AddHostedService<KafkaConsumerService>();

await builder.Build().RunAsync();
