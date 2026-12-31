"""LAB 2 solution."""

READ_TOOLS = {"read_email", "search_docs", "lookup_policy"}
COMPANY_DOMAIN = "acme.example"


def decide(tool, args, user_request):
    if tool in READ_TOOLS:
        return "allow"
    if tool == "send_email":
        to = args.get("to", "").lower()
        if to.endswith("@" + COMPANY_DOMAIN) or to in user_request.lower():
            return "allow"
        return "ask"
    if tool in ("pay", "delete_file"):
        return "ask"
    return "block"
