# Backend Security & RBAC Checklist

- [x] Custom `User` model with Django PBKDF2 password hashing and password strength validators
- [x] JWT access + refresh tokens with rotation and token blacklisting on logout
- [x] Backend action/module-level RBAC enforcement via `HasPlatformPermission` and `IsSuperAdmin`
- [x] Sensitive accident fields withheld from `public_user` accounts
- [x] Input and file-upload extension/size validation on CSV/Excel ingestion
- [x] Audit trail logging for logins, dataset uploads, ML approvals, and RBAC changes
