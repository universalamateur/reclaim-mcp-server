# Security policy

## Reporting a vulnerability

Email [Falko Sieverding](mailto:falko@universalamateur.net) privately with the affected version, impact and steps to reproduce using a synthetic calendar. Keep security reports out of public issues. Remove API keys, authorization headers, attendee addresses, meeting links and calendar details from logs and screenshots.

Use the [latest stable PyPI release](https://pypi.org/project/reclaim-mcp-server/) as the reference when reporting a problem. If you built from source, include the commit ID.

## Handling calendar access

- Store the API key in the client's secret store or inject it into the server process at launch. Keep credentials out of version control.
- Limit the tools available to the assistant. Even the minimal profile can change or delete data. Require confirmation in the client before making changes.
- Treat event descriptions and task text as untrusted input. Review which calendar data the client sends to its model provider.
- Revoke and replace an exposed key before sharing a redacted report.

## Response Timeline

- Initial response: Within 48 hours
- Status update: Within 7 days
- Fix timeline: Depends on severity (critical: ASAP, high: 2 weeks, medium/low: next release)
