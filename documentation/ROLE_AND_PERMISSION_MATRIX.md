# Role and Permission Matrix

| Capability | Customer | Operator | Staff | Admin |
|---|---:|---:|---:|---:|
| Public browsing | Yes | Yes | Yes | Yes |
| Own profile | Yes | Yes | Yes | Yes |
| Submit operator application | Yes | Yes | Yes | Yes |
| Organization management | No | Owner/manager membership | Limited membership | Governed |
| Review applications | No | No | No | Yes |
| Review verification | No | No | No | Yes |
| Publish listings | No | Approved organization only | No | Governed |
| Reactivate accounts | No | No | No | Yes |
| Change customer/staff/admin roles | No | No | No | Yes |
| Change operator role | No | No | No | No; application workflow required |
| Django admin | No | No | Staff status only | Yes |

## Security invariants

- Public registration always creates CUSTOMER accounts.
- Operator role assignment requires approved organization membership.
- Staff and administrator access is controlled by authorized administrators.
- Django superusers are created only through controlled management operations.
- Role changes are audited and invalidate existing session state.
- Organization access is enforced by backend membership checks.
