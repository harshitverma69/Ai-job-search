# Production Checklist

## Security
- [ ] Rotate `APP_SECRET_KEY` and `ENCRYPTION_KEY`
- [ ] Configure Clerk authentication (replace dev headers)
- [ ] Enable HTTPS on all endpoints
- [ ] Store secrets in vault (AWS Secrets Manager, Doppler, etc.)
- [ ] Enable rate limiting
- [ ] Review audit logs regularly
- [ ] Never store platform passwords in plain text

## Infrastructure
- [ ] PostgreSQL with backups enabled
- [ ] Redis persistence configured
- [ ] Qdrant backed up or use Qdrant Cloud
- [ ] Docker images scanned for vulnerabilities
- [ ] Health checks configured on all services
- [ ] Auto-scaling policies defined

## AI & Automation
- [ ] OpenAI/Gemini API keys with usage limits
- [ ] Langfuse connected for observability
- [ ] Auto-apply approval gate enabled (`AUTO_APPLY_REQUIRE_APPROVAL=true`)
- [ ] Playwright runs in isolated workers
- [ ] CAPTCHA/MFA manual intervention documented

## Job Platforms
- [ ] API keys obtained where available
- [ ] robots.txt and ToS reviewed per platform
- [ ] Rate limits respected
- [ ] Mock connectors replaced with live APIs in production

## n8n
- [ ] Workflows imported and activated
- [ ] SMTP credentials configured
- [ ] Webhook URLs use production domains
- [ ] Error notifications enabled

## Monitoring
- [ ] Application logs aggregated (CloudWatch, Datadog, etc.)
- [ ] Uptime monitoring on API and frontend
- [ ] Database connection pool metrics
- [ ] AI cost tracking via Langfuse

## Testing
- [ ] CI pipeline passing
- [ ] Integration tests run against staging
- [ ] E2E tests for critical flows
- [ ] Load test auto-apply queue

## Compliance
- [ ] Privacy policy for user data
- [ ] GDPR/data retention policy
- [ ] User consent for automated applications
- [ ] Data encryption at rest verified
