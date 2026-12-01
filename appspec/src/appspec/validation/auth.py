"""Authentication and authorization consistency checks.

Catches RBAC mistakes the LLM (or a hand-authored spec) can make: a default
role that is not part of the role set, endpoints that require roles outside the
declared set, and role requirements on a spec where auth is disabled.  Running
inside ``validate()`` means these also drive the LLM correction loop.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from appspec.models import AppSpec
    from appspec.validation import ValidationIssue


def check_auth(spec: AppSpec, issues: list[ValidationIssue]) -> None:
    from appspec.validation import ValidationIssue

    auth = spec.auth
    roles = set(auth.roles)

    if auth.enabled and roles:
        if auth.default_role and auth.default_role not in roles:
            issues.append(ValidationIssue(
                "error", "auth.default_role",
                f"default_role '{auth.default_role}' is not one of the declared "
                f"roles ({', '.join(sorted(roles))})",
            ))
        elif not auth.default_role:
            issues.append(ValidationIssue(
                "warning", "auth.default_role",
                "auth has roles but no default_role — new users will fall back "
                "to the first role; set default_role explicitly",
            ))

    for k, ep in enumerate(spec.endpoints):
        route = f"{ep.method.value} {ep.path}"
        if ep.roles and not auth.enabled:
            issues.append(ValidationIssue(
                "warning", f"endpoints[{k}].roles",
                f"Endpoint '{route}' lists roles {ep.roles} but auth is disabled",
            ))
        for role in ep.roles:
            if roles and role not in roles:
                issues.append(ValidationIssue(
                    "error", f"endpoints[{k}].roles",
                    f"Endpoint '{route}' requires role '{role}' which is not in "
                    f"auth.roles ({', '.join(sorted(roles))})",
                ))
            elif not roles:
                issues.append(ValidationIssue(
                    "warning", f"endpoints[{k}].roles",
                    f"Endpoint '{route}' requires role '{role}' but auth.roles "
                    f"is empty",
                ))
