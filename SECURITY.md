# Flowdesk Security Policy

## 1. Core Security Principles
- Security by design.
- Privacy by default.
- Least-privilege access.
- User-controlled data.
- Secure defaults across all studios.
- No unnecessary network communication.

## 2. Local Data Protection
- Store user data locally by default.
- Never transmit project contents without explicit user consent.
- Validate data before importing or processing it.
- Protect application settings and sensitive information.
- Create safe and recoverable backups.

## 3. Native File Format Security
- Validate all imported `.flowdesk` files.
- Reject malformed or unsupported file structures.
- Prevent path traversal during file extraction.
- Set reasonable limits on file sizes and resource consumption.
- Never automatically execute imported content.
- Treat embedded resources and metadata as untrusted.

## 4. Input Validation
- Validate all user inputs.
- Handle malformed JSON safely.
- Prevent unsafe file paths.
- Validate imported diagrams, notes, and research data.
- Handle unexpected application states gracefully.

## 5. Dependency Security
- Use trusted dependencies.
- Review dependency licences.
- Monitor known vulnerabilities.
- Update vulnerable dependencies responsibly.
- Avoid unnecessary third-party packages.

## 6. Network Security
- Keep offline functionality available.
- Require user consent before external communication.
- Use HTTPS for supported network communication.
- Never expose private project data through unnecessary network requests.

## 7. Application Integrity
- Never execute arbitrary imported scripts.
- Never silently modify user files.
- Prevent accidental destructive operations.
- Provide clear confirmation for sensitive actions.
- Keep error messages informative without exposing secrets.

## 8. Security Updates
- Track security issues.
- Prioritize critical vulnerabilities.
- Document security-related changes.
- Maintain a security changelog.

## 9. Vulnerability Reporting
- Provide a responsible disclosure process.
- Document how researchers can report vulnerabilities.
- Investigate and document confirmed security issues.
- Publish fixes and relevant advisories.

## 10. Security Testing
- Unit tests for validation and permission logic.
- Tests for malformed imports.
- Tests for file-path handling.
- Dependency vulnerability checks.
- Regression tests for security fixes.

## 11. Security Transparency
- Clearly document security limitations.
- Never claim Flowdesk is completely secure.
- Explain what data is stored and where.
- Document network activity and external dependencies.

## Final Principle

Flowdesk must prioritize user data protection, predictable behavior, transparency, and user control over convenience.
