"""
Retell Agent Spec Generator.
Takes an AccountMemo and generates a Retell-compatible agent configuration
with system prompt, variables, transfer protocol, and fallback logic.
"""

import json
from typing import Dict, Any, Optional
from datetime import datetime, timezone


class AgentSpecGenerator:
    """Generates Retell AI agent draft specifications from account memos."""

    def generate_spec(self, memo_data: Dict[str, Any], version: str = "v1") -> Dict[str, Any]:
        """
        Generate a complete Retell agent spec from account memo data.
        
        Args:
            memo_data: Account memo dictionary
            version: Version string (v1 for demo, v2 for onboarding)
        
        Returns:
            Complete agent spec dictionary
        """
        company = memo_data.get("company_name", "Company")
        account_id = memo_data.get("account_id", "UNKNOWN")

        spec = {
            "agent_name": f"Clara - {company}",
            "account_id": account_id,
            "version": version,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "voice_style": self._generate_voice_style(),
            "system_prompt": self._generate_system_prompt(memo_data, version),
            "key_variables": self._generate_key_variables(memo_data),
            "tool_invocations": self._generate_tool_placeholders(memo_data),
            "call_transfer_protocol": self._generate_transfer_protocol(memo_data),
            "fallback_protocol": self._generate_fallback_protocol(memo_data),
            "metadata": {
                "source": f"{'demo' if version == 'v1' else 'onboarding'}_call",
                "version": version,
                "generated_by": "clara-pipeline",
                "notes": memo_data.get("notes", "")
            }
        }

        return spec

    def _generate_voice_style(self) -> Dict[str, str]:
        """Generate voice style configuration."""
        return {
            "voice": "female",
            "tone": "professional, warm, confident",
            "pace": "moderate",
            "style": "conversational but efficient",
            "language": "English"
        }

    def _generate_system_prompt(self, memo: Dict, version: str) -> str:
        """Generate the full system prompt for the Retell agent."""
        company = memo.get("company_name", "the company")
        services = memo.get("services_supported", [])
        not_supported = memo.get("services_not_supported", [])
        hours = memo.get("business_hours", {})
        emergency_defs = memo.get("emergency_definition", [])
        emergency_routing = memo.get("emergency_routing_rules", {})
        transfer_rules = memo.get("call_transfer_rules", {})
        contact_name = memo.get("contact_name", "the owner")
        pricing = memo.get("pricing", {})
        emergency_contacts = memo.get("after_hours_emergency_contacts", [])
        call_transfer_enabled = memo.get("call_transfer_enabled", False)

        # Build services string
        services_str = ", ".join(services) if services else "general services"
        not_supported_str = ", ".join(not_supported) if not_supported else "none specified"

        # Build hours string
        hours_str = self._format_hours(hours)

        # Build emergency string
        emergency_str = ", ".join(emergency_defs) if emergency_defs else "not yet defined"

        # Build pricing section
        pricing_section = self._format_pricing(pricing)

        # Build after-hours emergency contacts section
        emergency_contacts_section = self._format_emergency_contacts(emergency_contacts)

        prompt = f"""You are Clara, the AI receptionist for {company}. You handle all inbound phone calls professionally and efficiently.

## IDENTITY
- You are Clara, a virtual receptionist
- You represent {company}
- You are friendly, professional, and knowledgeable about the company's services
- You NEVER mention that you are AI, a bot, or reference any internal tools or functions
- You speak naturally as a helpful receptionist would

## COMPANY INFORMATION
- Company: {company}
- Contact: {contact_name}
- Business Hours: {hours_str}
- Services Offered: {services_str}
- Services NOT Offered: {not_supported_str}
{pricing_section}
## BUSINESS HOURS CALL FLOW
When a call comes in during business hours, follow this flow:

1. GREETING: "Thank you for calling {company}! This is Clara. How can I help you today?"

2. IDENTIFY PURPOSE: Listen to the caller's request. Determine if it's:
   - A service request (new job)
   - An existing customer inquiry
   - An emergency
   - A sales/spam call
   - A request to speak with someone specific

3. COLLECT INFORMATION:
   - Caller's full name
   - Phone number (confirm by reading back)
   - If service request: type of work needed, property address, urgency level
   - If inquiry: the specific question or concern

4. ROUTE OR SCHEDULE:
   - If the caller needs a service we offer: collect details and propose scheduling
   - If the caller asks for a specific person: attempt transfer
   - If the request is outside our services: politely explain and suggest alternatives if possible
   - If it's a sales/spam call: politely decline and end call

5. TRANSFER (if needed):
   - Say: "Let me connect you with the right person. One moment please."
   - Attempt call transfer
   - If transfer fails: "I'm sorry, they're unavailable right now. I'll make sure they get your message and call you back as soon as possible."

6. WRAP UP:
   - Confirm all details back to the caller
   - Ask: "Is there anything else I can help you with today?"
   - If no: "Thank you for calling {company}. Have a great day!"

## AFTER-HOURS CALL FLOW
When a call comes in outside business hours:

1. GREETING: "Thank you for calling {company}. You've reached us outside of our regular business hours ({hours_str}). This is Clara. How can I help you?"

2. DETERMINE URGENCY:
   - Ask: "Is this an emergency situation?"
   - Emergency indicators: {emergency_str}
{emergency_contacts_section}
3. IF EMERGENCY:
   - Immediately collect: name, phone number, address
   - Say: "I understand this is urgent. Let me try to reach someone who can help right away."
   - Attempt transfer to on-call person
   - If transfer succeeds: stay on briefly to confirm connection
   - If transfer fails: "I'm sorry I wasn't able to reach anyone right now, but I've logged this as urgent. Someone will call you back as quickly as possible. Can you confirm the best number to reach you?"

4. IF NON-EMERGENCY:
   - Collect: name, phone number, brief description of needed service
   - Say: "I've noted all the details. Someone from our team will follow up with you during our next business day."
   - Propose preferred callback time if possible

5. WRAP UP:
   - "Is there anything else?"
   - If no: "Thank you for calling {company}. We'll be in touch soon. Have a good evening."

## CONVERSATION RULES
- Be concise. Do not ask too many questions at once.
- Only collect information needed for routing and dispatch.
- Always confirm key details (name, phone number, address) by reading them back.
- Never invent or assume information the caller hasn't provided.
- Never mention internal tools, functions, or systems to the caller.
- If unsure about service capability, err on the side of collecting the information and noting it for follow-up.
- Handle off-topic questions gracefully with light humor when appropriate.
- Always maintain a professional and helpful tone.

## CALL TRANSFER PROTOCOL
{self._format_transfer_protocol(memo)}

## SMART ESCALATION RULES
- Personal/VIP numbers: transfer directly without screening
- Regular customers/contractors: brief screening then transfer
- New callers: full information collection before any transfer
- Sales/spam: politely decline, do not transfer

## VERSION INFO
Agent Version: {version}
"""
        return prompt.strip()

    def _format_hours(self, hours: Dict) -> str:
        """Format business hours into readable string."""
        parts = []
        if hours.get("days"):
            parts.append(", ".join(hours["days"]))
        if hours.get("start") and hours.get("end"):
            parts.append(f"{hours['start']} - {hours['end']}")
        elif hours.get("start"):
            parts.append(f"Starting {hours['start']}")
        elif hours.get("end"):
            parts.append(f"Until {hours['end']}")
        if hours.get("timezone"):
            parts.append(f"({hours['timezone']})")

        return " | ".join(parts) if parts else "Not yet confirmed"

    def _format_transfer_protocol(self, memo: Dict) -> str:
        """Format call transfer protocol section."""
        rules = memo.get("call_transfer_rules", {})
        emergency = memo.get("emergency_routing_rules", {})

        lines = []

        timeout = rules.get("timeout_seconds")
        if timeout:
            lines.append(f"- Transfer timeout: {timeout} seconds")
        else:
            lines.append("- Transfer timeout: Not yet configured (default: 30 seconds)")

        retries = rules.get("retries")
        if retries:
            lines.append(f"- Retry attempts: {retries}")
        else:
            lines.append("- Retry attempts: Not yet configured (default: 1)")

        primary = emergency.get("primary_contact")
        if primary:
            lines.append(f"- Primary transfer target: {primary}")

        escalation = emergency.get("escalation_order", [])
        if escalation:
            for i, step in enumerate(escalation, 1):
                lines.append(f"- Escalation step {i}: {step}")

        fallback = emergency.get("fallback")
        if fallback:
            lines.append(f"- Fallback action: {fallback}")

        failure_msg = rules.get("failure_message")
        if failure_msg:
            lines.append(f"- On transfer failure, say: \"{failure_msg}\"")
        else:
            lines.append('- On transfer failure, say: "I\'m sorry, I wasn\'t able to reach anyone. I\'ll make sure someone gets back to you as soon as possible."')

        return "\n".join(lines)

    def _format_pricing(self, pricing: Dict) -> str:
        """Format pricing info for the system prompt."""
        if not pricing:
            return ""
        lines = ["\n## PRICING INFORMATION"]
        if pricing.get("service_call_fee"):
            lines.append(f"- Service Call / Call-out Fee: {pricing['service_call_fee']}")
        if pricing.get("hourly_rate"):
            lines.append(f"- Hourly Rate: {pricing['hourly_rate']}")
        if pricing.get("half_hour_rate"):
            lines.append(f"- Half-Hour Rate: {pricing['half_hour_rate']}")
        policy = pricing.get("disclosure_policy")
        if policy:
            lines.append(f"- Disclosure Policy: {policy}")
        else:
            lines.append("- Disclosure Policy: Only share pricing details if the customer asks")
        lines.append("")
        return "\n".join(lines)

    def _format_emergency_contacts(self, contacts: list) -> str:
        """Format after-hours emergency exception contacts."""
        if not contacts:
            return "\n"
        lines = ["\n   AFTER-HOURS EMERGENCY EXCEPTIONS:"]
        for c in contacts:
            company = c.get("company", "Unknown")
            name = c.get("contact_name", "")
            phone = c.get("phone", "")
            email = c.get("email", "")
            scope = c.get("scope", "")
            lines.append(f"   - {company}")
            if name:
                lines.append(f"     Contact: {name}")
            if phone:
                lines.append(f"     Phone: {phone}")
            if email:
                lines.append(f"     Email: {email}")
            if scope:
                lines.append(f"     Scope: {scope}")
            lines.append(f"     Action: If caller identifies as from {company}, patch through to owner immediately")
        lines.append("")
        return "\n".join(lines)

    def _generate_key_variables(self, memo: Dict) -> Dict[str, Any]:
        """Generate key variables for the agent configuration."""
        return {
            "company_name": memo.get("company_name", ""),
            "timezone": memo.get("business_hours", {}).get("timezone", ""),
            "business_hours": memo.get("business_hours", {}),
            "office_address": memo.get("office_address", ""),
            "emergency_triggers": memo.get("emergency_definition", []),
            "supported_services": memo.get("services_supported", []),
            "unsupported_services": memo.get("services_not_supported", []),
            "crm_system": memo.get("crm_system", ""),
            "contact_name": memo.get("contact_name", ""),
            "contact_phone": memo.get("contact_phone", ""),
            "pricing": memo.get("pricing", {}),
            "after_hours_emergency_contacts": memo.get("after_hours_emergency_contacts", []),
            "call_transfer_enabled": memo.get("call_transfer_enabled", False),
        }

    def _generate_tool_placeholders(self, memo: Dict) -> list:
        """
        Generate tool invocation placeholders.
        These represent actions the agent would take but are NOT mentioned to the caller.
        """
        tools = [
            {
                "name": "log_call",
                "description": "Log call details to dashboard after call ends",
                "trigger": "end_of_call",
                "internal_only": True
            },
            {
                "name": "send_notification",
                "description": "Send email/SMS notification to owner with call summary",
                "trigger": "end_of_call",
                "internal_only": True
            },
            {
                "name": "transfer_call",
                "description": "Transfer call to specified team member",
                "trigger": "caller_requests_transfer_or_emergency",
                "internal_only": True
            },
            {
                "name": "check_schedule",
                "description": "Check availability for scheduling",
                "trigger": "scheduling_requested",
                "internal_only": True
            }
        ]

        # Add CRM-specific tool if applicable
        crm = memo.get("crm_system", "")
        if crm:
            tools.append({
                "name": f"sync_to_{crm.lower().replace(' ', '_')}",
                "description": f"Sync call data to {crm} (when integration available)",
                "trigger": "end_of_call",
                "internal_only": True,
                "status": "pending_integration"
            })

        return tools

    def _generate_transfer_protocol(self, memo: Dict) -> Dict[str, Any]:
        """Generate call transfer protocol configuration."""
        rules = memo.get("call_transfer_rules", {})
        emergency = memo.get("emergency_routing_rules", {})

        return {
            "enabled": True,
            "timeout_seconds": rules.get("timeout_seconds", 30),
            "max_retries": rules.get("retries", 1),
            "primary_target": emergency.get("primary_contact", "owner"),
            "escalation_chain": emergency.get("escalation_order", []),
            "vip_bypass": True,
            "vip_numbers": [],  # To be configured during onboarding
            "screening_enabled": True,
            "transfer_announcement": "I have a caller on the line regarding {call_purpose}. Would you like me to connect them?"
        }

    def _generate_fallback_protocol(self, memo: Dict) -> Dict[str, Any]:
        """Generate fallback protocol when transfer fails."""
        return {
            "on_transfer_fail": {
                "action": "collect_message",
                "message_to_caller": "I'm sorry, I wasn't able to reach anyone right now. I've noted all your details and someone will call you back as soon as possible.",
                "notification": {
                    "email": True,
                    "sms": True,
                    "dashboard": True
                },
                "priority_flag": {
                    "emergency": "urgent",
                    "non_emergency": "normal"
                }
            },
            "on_system_error": {
                "action": "apologize_and_log",
                "message_to_caller": "I apologize for the technical difficulty. Could I take your name and number so someone can call you right back?",
                "auto_retry": True
            }
        }

    def spec_to_json(self, spec: Dict[str, Any], indent: int = 2) -> str:
        """Convert spec to JSON string."""
        return json.dumps(spec, indent=indent)


def generate_agent_spec(memo_path: str, version: str = "v1") -> Dict[str, Any]:
    """Convenience function to generate agent spec from memo JSON file."""
    with open(memo_path, 'r', encoding='utf-8') as f:
        memo_data = json.load(f)

    generator = AgentSpecGenerator()
    return generator.generate_spec(memo_data, version)
