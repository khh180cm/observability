# Model Context Protocol (MCP) Configuration

This directory contains MCP server configurations for integrating AWS CloudWatch with AI tools like Claude.

## Architecture Overview

This project uses **AWS ADOT Collector** to send telemetry to AWS services:
- **Metrics**: CloudWatch Metrics (namespace: `Observability/Django`)
- **Logs**: CloudWatch Logs (log group: `/aws/observability/django`)
- **Traces**: AWS X-Ray
- **Errors**: CloudWatch Logs Insights

## Setup Instructions

### 1. Configure AWS Credentials

Ensure you have AWS credentials configured with appropriate permissions:

```bash
# Option 1: AWS CLI credentials
aws configure

# Option 2: Environment variables (already in .env)
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
AWS_REGION=ap-northeast-2
```

**Required IAM Permissions**:
- `logs:FilterLogEvents`, `logs:DescribeLogGroups`, `logs:DescribeLogStreams` (CloudWatch Logs)
- `cloudwatch:GetMetricData`, `cloudwatch:ListMetrics` (CloudWatch Metrics)
- `xray:GetTraceSummaries`, `xray:BatchGetTraces`, `xray:GetServiceGraph` (X-Ray)

### 2. Update MCP Configuration

Edit `.mcp/servers.json` and update AWS region if needed (defaults to `ap-northeast-2`).

### 3. Configure Claude Desktop

Add the following to your Claude Desktop configuration file:

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "cloudwatch-logs": {
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-aws-cloudwatch-logs"],
      "env": {
        "AWS_REGION": "ap-northeast-2"
      }
    }
  }
}
```

**Note**: AWS credentials are automatically loaded from `~/.aws/credentials` or environment variables.

### 4. Restart Claude Desktop

After updating the configuration, restart Claude Desktop to load the MCP servers.

## Available MCP Capabilities

### CloudWatch Logs MCP Server
- Query logs using CloudWatch Logs Insights
- Search by trace_id, error messages, or custom filters
- Analyze request/response patterns
- Filter by log level (INFO, WARNING, ERROR)
- Access structured JSON logs from APILoggingMiddleware

## Usage Examples

Once configured, you can ask Claude to:

- "Show me ERROR logs from the last hour in CloudWatch"
- "Query logs for trace_id abc123 to see the full request flow"
- "What are the slowest API endpoints based on CloudWatch logs?"
- "Show me all 500 errors from /api/server-error endpoint"
- "Analyze Celery task failures in the logs"
- "Find requests with response time > 1 second"

## CloudWatch Logs Insights Query Examples

Common queries for analyzing observability data:

```sql
-- Find all ERROR logs in the last hour
fields @timestamp, level, message, trace_id, path
| filter level = "ERROR"
| sort @timestamp desc
| limit 50

-- Query by trace_id to see full request flow
fields @timestamp, message, method, path, status_code, response_time_ms
| filter trace_id = "your-trace-id-here"
| sort @timestamp asc

-- Find slow requests (response time > 1000ms)
fields @timestamp, method, path, response_time_ms, status_code, trace_id
| filter response_time_ms > 1000
| sort response_time_ms desc
| limit 20

-- Analyze error rate by endpoint
fields path, status_code
| filter status_code >= 400
| stats count(*) as error_count by path
| sort error_count desc
```

## Alternative: Amazon Managed Grafana

For teams preferring a unified dashboard, see `docs/GRAFANA_SETUP.md` for integrating CloudWatch data with Amazon Managed Grafana.

## Security Notes

- Keep AWS credentials secure and never commit them to version control
- Use IAM roles instead of access keys in production (ECS Task Roles)
- Grant minimal required permissions (read-only access to CloudWatch/X-Ray)
- For production, use dedicated service accounts or IAM roles with limited scopes
- Consider using AWS SSO for temporary credentials

## Troubleshooting

If MCP servers don't work:

1. Ensure Node.js is installed (`node --version`)
2. Verify AWS credentials are configured (`aws sts get-caller-identity`)
3. Check IAM permissions for CloudWatch Logs, Metrics, and X-Ray
4. Ensure ADOT Collector is running and sending data to AWS
5. Verify log group `/aws/observability/django` exists in CloudWatch
6. Check Claude Desktop logs for MCP connection errors
7. Restart Claude Desktop after configuration changes

## Accessing AWS Services Directly

**CloudWatch Logs**: https://ap-northeast-2.console.aws.amazon.com/cloudwatch/home?region=ap-northeast-2#logsV2:log-groups/log-group/$252Faws$252Fobservability$252Fdjango

**CloudWatch Metrics**: https://ap-northeast-2.console.aws.amazon.com/cloudwatch/home?region=ap-northeast-2#metricsV2:graph=~();namespace=Observability/Django

**X-Ray Service Map**: https://ap-northeast-2.console.aws.amazon.com/xray/home?region=ap-northeast-2#/service-map
