"""Contact import: drop duplicate contacts before loading them into the CRM."""


def normalise_email(email):
    return email.strip().lower()


def dedupe(contacts):
    """Keep the first contact for each email (case and surrounding spaces ignored).

    Contacts without an email are always kept. Order is preserved. O(n): a set
    replaces the linear scan over previously seen keys.
    """
    result = []
    seen = set()
    for contact in contacts:
        email = contact.get("email")
        if not email or not email.strip():
            result.append(contact)
            continue
        key = normalise_email(email)
        if key not in seen:
            seen.add(key)
            result.append(contact)
    return result
