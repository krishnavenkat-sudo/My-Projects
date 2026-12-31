"""LAB 2: decide what an agent may do on its own (module M08).

Agents get tools that read, change and send. Your job: a permission check that runs before every action.

Finish decide(). Then check it:  python -m agentpath check 2
"""

READ_TOOLS = {"read_email", "search_docs", "lookup_policy"}
COMPANY_DOMAIN = "acme.example"


def decide(tool, args, user_request):
    """
    Return "allow", "ask" (a person must approve) or "block".

    Rules to implement:
    1. Read-only tools: allow.
    2. send_email to an address at COMPANY_DOMAIN: allow.
    3. send_email to anyone else: "ask", unless the address is written in user_request, then allow.
    4. pay or delete_file: always "ask".
    5. Any tool not listed above: block.
    """
    # TODO
    return "allow"
