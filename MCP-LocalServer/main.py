from fastmcp import FastMCP

mcp = FastMCP(name="IT Helpdesk MCP Server")

@mcp.tool
def classify_ticket(issueDescription:str)->dict:
    """
    This will classify IT help desk ticket based on the description.
    """

    issue = issueDescription.lower()
    
    if any(word in issue for word in ["vpn","network","wifi","internet"]):
        categroy = "network"
        team="Infrasctructure team"
    elif any(word in issue for word in ["password","authentication","login","account"]):
        categroy = "access management"
        team="Access management team"
    elif any(word in issue for word in ["laptop","screen","mouse","keyword","hardware"]):
        categroy = "hardware"
        team="Desktop management team"
    elif any(word in issue for word in ["email","outlook","mail","inbox"]):
        categroy = "email"
        team="messaging team"
    else:
        categroy="General Softeare"
        team = "App Support"

    return{
        "category" : categroy,
        "assigned_team" : team
    }

@mcp.tool        
def estimate_priority(issue_description:str)->dict:
    """
    Estimate ticket priority based on the deterministic business rules
    """

    issue = issue_description.lower()

    if any(word in issue for word in ["production","critical","down","outrage"]):
        priority="critical"
        sla="1 hour"
    elif any(word in issue for word in ["unable","blocked","cannot","failed"]):
        priority="high"
        sla="4 hours"
    elif any(word in issue for word in ["slow","error","issue"]):
        priority="medium"
        sla="8 hours"
    else:
        priority="low"
        sla="2 Business Days"

    return{
        "priority":priority,
        "sla":sla
    }

@mcp.tool
def generate_troubleshooting_steps(issue_type: str) -> list[str]:
    """
    Return standard troubleshooting steps for common issues.
    """

    issue = issue_type.lower()

    if issue == "vpn":
        return [
            "Check internet connectivity.",
            "Restart the VPN client.",
            "Verify your credentials.",
            "Reconnect to the VPN.",
            "Contact Infrastructure Team if the issue persists."
        ]

    elif issue == "password":
        return [
            "Verify the username.",
            "Check if Caps Lock is enabled.",
            "Reset the password if needed.",
            "Try logging in again."
        ]

    elif issue == "email":
        return [
            "Check internet connectivity.",
            "Restart Outlook.",
            "Verify mailbox quota.",
            "Check server connection."
        ]

    else:
        return [
            "Restart the application.",
            "Reboot the computer.",
            "Capture the error message.",
            "Contact IT Support if unresolved."
        ]


@mcp.tool
def estimate_resolution_time(priority: str) -> str:
    """
    Estimate the expected resolution time.
    """

    priority = priority.lower()

    mapping = {
        "critical": "Within 2 Hours",
        "high": "Within 8 Hours",
        "medium": "Within 1 Business Day",
        "low": "Within 3 Business Days"
    }

    return mapping.get(priority,"to be determined")




if __name__ == "__main__":
    mcp.run()


#commant tu run inspector -> npx @modelcontextprotocol/inspector uv run python main.py
#command to run fastmcp server -> uv run fastmcp run main.py