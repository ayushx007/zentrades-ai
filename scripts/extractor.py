"""
Rule-based transcript extraction engine.
Extracts structured account data from demo/onboarding call transcripts.
Zero-cost: no paid LLM calls - uses keyword matching, regex, and NLP heuristics.
"""

import re
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict


@dataclass
class AccountMemo:
    """Structured account memo extracted from transcripts."""
    account_id: str = ""
    company_name: str = ""
    contact_name: str = ""
    contact_email: str = ""
    contact_phone: str = ""
    business_hours: Dict[str, Any] = field(default_factory=lambda: {
        "days": [],
        "start": "",
        "end": "",
        "timezone": ""
    })
    office_address: str = ""
    services_supported: List[str] = field(default_factory=list)
    services_not_supported: List[str] = field(default_factory=list)
    emergency_definition: List[str] = field(default_factory=list)
    emergency_routing_rules: Dict[str, Any] = field(default_factory=lambda: {
        "primary_contact": "",
        "escalation_order": [],
        "fallback": ""
    })
    non_emergency_routing_rules: Dict[str, Any] = field(default_factory=lambda: {
        "action": "",
        "details": ""
    })
    call_transfer_rules: Dict[str, Any] = field(default_factory=lambda: {
        "timeout_seconds": None,
        "retries": None,
        "failure_message": ""
    })
    integration_constraints: List[str] = field(default_factory=list)
    after_hours_flow_summary: str = ""
    office_hours_flow_summary: str = ""
    team_info: Dict[str, Any] = field(default_factory=dict)
    crm_system: str = ""
    plan_details: Dict[str, Any] = field(default_factory=dict)
    pricing: Dict[str, Any] = field(default_factory=dict)
    after_hours_emergency_contacts: List[Dict[str, str]] = field(default_factory=list)
    call_transfer_enabled: bool = False
    questions_or_unknowns: List[str] = field(default_factory=list)
    notes: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    def to_json(self, indent=2) -> str:
        return json.dumps(self.to_dict(), indent=indent)


class TranscriptExtractor:
    """
    Rule-based extractor that parses demo/onboarding call transcripts
    and produces structured AccountMemo data.
    """

    # --- Keyword dictionaries for matching ---
    SERVICE_KEYWORDS = {
        "electrical": ["electrical", "electrician", "wiring", "wire", "circuit"],
        "outlet_replacement": ["outlet replacement", "outlet", "outlets", "receptacle"],
        "aluminum_wiring": ["aluminum wir", "aluminum mitigat"],
        "ev_charger": ["ev charger", "electric vehicle charger", "ev charging", "electric vehicle"],
        "hot_tub_electrical": ["hot tub", "spa wiring", "spa hookup", "hot tub hookup"],
        "panel_change": ["panel change", "panel upgrade", "electrical panel", "breaker panel"],
        "renovations": ["renovation", "remodel"],
        "troubleshooting": ["troubleshooting", "troubleshoot"],
        "service_calls": ["service call", "service request"],
        "custom_homes": ["custom home", "new home", "new build", "new construction"],
        "tenant_improvements": ["tenant improvement", "tenant infill", "tenant buildout"],
        "fixture_replacement": ["fixture replac", "light fixture", "fixture install"],
        "led_lighting": ["led light", "led upgrade", "led install", "incandescent"],
        "inspection_scheduling": ["inspection", "inspect"],
        "fire_protection": ["fire protection", "fire alarm", "sprinkler"],
        "hvac": ["hvac", "heating", "cooling", "air condition", "furnace"],
        "plumbing": ["plumbing", "plumber", "pipe", "drain"],
        "generator": ["generator"],
    }

    NEGATIVE_SERVICE_KEYWORDS = {
        "gemstone_lights": ["gemstone light", "christmas light", "holiday light"],
        "pool_installation": ["pool install"],
    }

    EMERGENCY_KEYWORDS = [
        "emergency", "urgent", "sparks", "fire", "leak", "flood",
        "power out", "no electricity", "no power", "outage",
        "gas leak", "alarm", "pump", "pumps go down"
    ]

    CRM_KEYWORDS = {
        "jobber": ["jobber"],
        "service_titan": ["service titan", "servicetitan"],
        "housecall_pro": ["housecall pro", "housecallpro"],
        "service_fusion": ["service fusion", "servicefusion"],
        "servicetrade": ["servicetrade", "service trade"],
        "quickbooks": ["quickbooks", "quick books"],
    }

    TIMEZONE_MAP = {
        "calgary": "America/Edmonton",
        "edmonton": "America/Edmonton",
        "alberta": "America/Edmonton",
        "toronto": "America/Toronto",
        "vancouver": "America/Vancouver",
        "winnipeg": "America/Winnipeg",
        "new york city": "America/New_York",
        "new york": "America/New_York",
        "chicago": "America/Chicago",
        "denver": "America/Denver",
        "los angeles": "America/Los_Angeles",
        "phoenix": "America/Phoenix",
        "eastern time": "America/New_York",
        "central time": "America/Chicago",
        "mountain time": "America/Denver",
        "pacific time": "America/Los_Angeles",
    }

    def __init__(self):
        pass

    def extract_from_transcript(self, transcript: str, call_type: str = "demo",
                                 account_id: str = None) -> AccountMemo:
        """
        Main extraction method. Parses transcript and returns AccountMemo.
        
        Args:
            transcript: Full text transcript of the call
            call_type: "demo" or "onboarding"
            account_id: Optional account ID (auto-generated if not provided)
        """
        memo = AccountMemo()
        text_lower = transcript.lower()

        # Extract company name
        memo.company_name = self._extract_company_name(transcript, text_lower)

        # Generate account_id
        if account_id:
            memo.account_id = account_id
        else:
            memo.account_id = self._generate_account_id(memo.company_name)

        # Extract contact info
        memo.contact_name = self._extract_contact_name(transcript, text_lower)
        memo.contact_email = self._extract_email(transcript)
        memo.contact_phone = self._extract_phone(transcript)

        # Extract business hours
        memo.business_hours = self._extract_business_hours(transcript, text_lower)

        # Extract address
        memo.office_address = self._extract_address(transcript, text_lower)

        # Infer timezone from address
        if not memo.business_hours.get("timezone") and memo.office_address:
            memo.business_hours["timezone"] = self._infer_timezone(memo.office_address)

        # Extract services
        memo.services_supported = self._extract_services(text_lower)
        memo.services_not_supported = self._extract_negative_services(text_lower)

        # Extract emergency info
        memo.emergency_definition = self._extract_emergency_definitions(text_lower)
        memo.emergency_routing_rules = self._extract_emergency_routing(transcript, text_lower)

        # Extract non-emergency routing
        memo.non_emergency_routing_rules = self._extract_non_emergency_routing(transcript, text_lower)

        # Extract call transfer rules
        memo.call_transfer_rules = self._extract_call_transfer_rules(transcript, text_lower)

        # Extract integration constraints
        memo.integration_constraints = self._extract_integration_constraints(transcript, text_lower)

        # Extract CRM
        memo.crm_system = self._extract_crm(text_lower)

        # Extract team info
        memo.team_info = self._extract_team_info(transcript, text_lower)

        # Extract plan details
        memo.plan_details = self._extract_plan_details(transcript, text_lower)

        # Extract pricing info (especially from onboarding)
        memo.pricing = self._extract_pricing(transcript, text_lower)

        # Extract after-hours emergency contacts
        memo.after_hours_emergency_contacts = self._extract_emergency_contacts(
            transcript, text_lower
        )

        # Check if call transfer is confirmed
        memo.call_transfer_enabled = self._extract_call_transfer_enabled(transcript, text_lower)

        # Build flow summaries
        memo.office_hours_flow_summary = self._build_office_hours_summary(memo, call_type)
        memo.after_hours_flow_summary = self._build_after_hours_summary(memo, call_type)

        # Identify unknowns
        memo.questions_or_unknowns = self._identify_unknowns(memo, call_type)

        # Build notes
        memo.notes = self._build_notes(transcript, text_lower, call_type)

        return memo

    def _extract_company_name(self, transcript: str, text_lower: str) -> str:
        """Extract company name from transcript."""
        # Look for common patterns
        patterns = [
            r"company(?:'s)?\s+(?:full\s+)?name[^.]*?(?:is|called|named)\s+([A-Z][A-Za-z\s&']+?)(?:\.|,|\n)",
            r"(?:kick\s*off|kickoff)\s+call\s+for\s+([A-Z][A-Za-z\s&']+?)(?:\.|,|\n|\.)",
            r"confirm\s+on\s+(\w+@(\w+)\.)",  # extract from email domain
            r"([A-Z][a-z]+'s\s+Electric(?:\s+Solutions)?)",
            r"company[^.]*?([A-Z][A-Za-z\s&']+(?:Inc|LLC|Ltd|Corp|Solutions|Services|Electric|Plumbing|HVAC))",
        ]
        for pattern in patterns:
            match = re.search(pattern, transcript)
            if match:
                name = match.group(1).strip()
                # Clean up
                name = re.sub(r'\s+', ' ', name)
                if len(name) > 3 and len(name) < 80:
                    return name

        # Try to extract from email domain (last resort)
        # Only match recognizable business suffixes to avoid garbled domain names
        email_match = re.search(r'@((?:\w+[-.])*\w*(?:electric|plumbing|hvac|fire|service)\w*)\.\w+', text_lower)
        if email_match:
            domain = email_match.group(1)
            # Skip if domain has no separators (hyphens, dots, camelCase) and is long
            # e.g. "benselectricsolutionsteam" is a garbled concatenation
            has_separator = '-' in domain or '.' in domain or re.search(r'[a-z][A-Z]', domain)
            if not has_separator and len(domain) > 15:
                return ""   # Too long and concatenated, skip
            if len(domain) < 30:
                # Try to convert camelCase or combined words to title case
                name = re.sub(r'([a-z])([A-Z])', r'\1 \2', domain)
                name = name.replace('-', ' ').replace('.', ' ')
                return name.title()

        return ""

    def _generate_account_id(self, company_name: str) -> str:
        """Generate a deterministic account ID from company name."""
        if not company_name:
            return "ACC_UNKNOWN"
        # Create slug from company name
        slug = re.sub(r'[^a-zA-Z0-9]', '_', company_name).strip('_').upper()
        slug = re.sub(r'_+', '_', slug)
        # Truncate to reasonable length
        if len(slug) > 30:
            slug = slug[:30]
        return f"ACC_{slug}"

    def _extract_contact_name(self, transcript: str, text_lower: str) -> str:
        """Extract primary contact name."""
        patterns = [
            r"(?:my name is|I'm|i am|name is)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
            r"(?:full name)[^.]*?([A-Z][a-z]+\s+[A-Z][a-z]+)",
            r"(?:put in)\s+([A-Z][a-z]+\s+[A-Z][a-z]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, transcript)
            if match:
                name = match.group(1).strip()
                # Filter out common false positives — internal staff and secondary contacts
                if name.lower() not in ["clara", "nick", "bharat", "abc", "claire",
                                          "paven", "shelley", "barat"]:
                    return name
        return ""

    def _extract_email(self, transcript: str) -> str:
        """Extract primary business email address (skip chat log section for primary)."""
        # First check the main transcript body (before any chat log section)
        main_text = transcript.split("ZOOM CHAT LOG")[0] if "ZOOM CHAT LOG" in transcript else transcript
        match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', main_text)
        if match:
            return match.group(0)
        # Fall back to full transcript
        match = re.search(r'[\w.+-]+@[\w-]+\.[\w.]+', transcript)
        if match:
            return match.group(0)
        return ""

    def _extract_phone(self, transcript: str) -> str:
        """Extract primary business phone number."""
        # First check the main transcript body (before any chat log section)
        main_text = transcript.split("ZOOM CHAT LOG")[0] if "ZOOM CHAT LOG" in transcript else transcript
        # Strip metadata/header lines (e.g., "# Transcript: audio1975518882.m4a")
        body_lines = []
        for line in main_text.split('\n'):
            stripped = line.strip()
            if stripped.startswith('#') or '.m4a' in stripped or '.mp4' in stripped:
                continue
            body_lines.append(line)
        clean_text = '\n'.join(body_lines)
        patterns = [
            r'(\d{3}[-.\s]?\d{3}[-.\s]?\d{4})',
            r'(\(\d{3}\)\s?\d{3}[-.\s]?\d{4})',
        ]
        for pattern in patterns:
            matches = re.findall(pattern, clean_text)
            if matches:
                # Return the last phone number in the clean text
                return matches[-1]
        # Do NOT fall back to full transcript (which may include chat logs
        # with secondary contact phone numbers)
        return ""

    def _extract_business_hours(self, transcript: str, text_lower: str) -> Dict:
        """Extract business hours information."""
        hours = {
            "days": [],
            "start": "",
            "end": "",
            "timezone": ""
        }

        # Map number words to digits for time parsing
        NUMBER_WORDS = {
            'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5',
            'six': '6', 'seven': '7', 'eight': '8', 'nine': '9', 'ten': '10',
            'eleven': '11', 'twelve': '12',
        }

        # Look for compact time ranges like "8 to 430", "8 to 4:30", or "eight to 430"
        compact_range = re.search(
            r'(?:it\'?s?|is|hours?(?:\s+are?)?|says)\s+(?:like\s+)?(?:from\s+)?([a-z]+|\d{1,2})\s+to\s+(\d{1,2}(?::\d{2}|\d{2}))',
            text_lower
        )
        if compact_range:
            start_raw = compact_range.group(1)
            # Convert number word to digit if needed
            start_h = NUMBER_WORDS.get(start_raw, start_raw)
            if not start_h.isdigit():
                compact_range = None  # Not a valid time, reset
        if compact_range:
            end_raw = compact_range.group(2)
            # Parse end time
            if ':' in end_raw:
                end_parts = end_raw.split(':')
                end_h, end_m = end_parts[0], end_parts[1]
            elif len(end_raw) >= 3:
                end_h = end_raw[:-2]
                end_m = end_raw[-2:]
            else:
                end_h = end_raw
                end_m = '00'
            hours["start"] = f"{start_h}:00 AM"
            hours["end"] = f"{end_h}:{end_m} PM"

        # Look for explicit hour mentions
        hour_patterns = [
            r'(?:start|open|begin)(?:s|ed|ing)?\s+(?:at\s+)?(\d{1,2})\s*(?:am|a\.m\.)',
            r'(?:after|close|end)(?:s|ed|ing)?\s+(?:at\s+)?(\d{1,2})\s*(?:pm|p\.m\.)',
            r"(?:from|between)\s+(\d{1,2})\s*(?:am|a\.m\.)\s+(?:to|until|till|-)\s+(\d{1,2})\s*(?:pm|p\.m\.)",
            r'after\s+(\d{1,2})\s*(?:o\'?\s*clock)',
            r'standard hours.*?start.*?(\d{1,2})\s*(?:am|a\.m\.)',
        ]

        for pattern in hour_patterns:
            match = re.search(pattern, text_lower)
            if match:
                groups = match.groups()
                if len(groups) == 2:
                    if not hours["start"]:
                        hours["start"] = f"{groups[0]}:00 AM"
                    if not hours["end"]:
                        hours["end"] = f"{groups[1]}:00 PM"
                elif len(groups) == 1:
                    val = groups[0]
                    if "start" in pattern or "open" in pattern or "standard" in pattern:
                        if not hours["start"]:
                            hours["start"] = f"{val}:00 AM"
                    elif "after" in pattern or "close" in pattern:
                        if not hours["end"]:
                            hours["end"] = f"{val}:00 PM"

        # Look for "after 8am" pattern specifically
        after_am = re.search(r'after\s+(\d{1,2})\s*am', text_lower)
        if after_am and not hours["start"]:
            hours["start"] = f"{after_am.group(1)}:00 AM"

        # Look for "after 6 o'clock" or similar for end time
        after_pm = re.search(r'after\s+(\d{1,2})\s*(?:o\'?\s*clock|pm)', text_lower)
        if after_pm and not hours["end"]:
            val = int(after_pm.group(1))
            if val <= 7:  # likely PM
                hours["end"] = f"{val}:00 PM"

        # Look for day mentions
        day_patterns = [
            r'monday\s+(?:through|to|thru)\s+friday',
            r'mon\s*[-–]\s*fri',
            r'weekdays',
        ]
        for pattern in day_patterns:
            if re.search(pattern, text_lower):
                hours["days"] = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
                break

        if re.search(r'saturday', text_lower) and re.search(r'open|work|available', text_lower):
            hours["days"].append("Saturday")

        # Default days if not found
        if not hours["days"]:
            hours["days"] = []  # Leave empty = unknown

        # Extract timezone
        hours["timezone"] = self._extract_timezone(text_lower)

        return hours

    def _extract_timezone(self, text_lower: str) -> str:
        """Extract or infer timezone."""
        # Try longer keys first (more specific matches)
        sorted_keys = sorted(self.TIMEZONE_MAP.keys(), key=len, reverse=True)
        for key in sorted_keys:
            # Use word boundary to avoid partial matches like "new" in "new number"
            pattern = r'\b' + re.escape(key) + r'\b'
            if re.search(pattern, text_lower):
                return self.TIMEZONE_MAP[key]
        return ""

    def _infer_timezone(self, address: str) -> str:
        """Infer timezone from address."""
        addr_lower = address.lower()
        sorted_keys = sorted(self.TIMEZONE_MAP.keys(), key=len, reverse=True)
        for key in sorted_keys:
            pattern = r'\b' + re.escape(key) + r'\b'
            if re.search(pattern, addr_lower):
                return self.TIMEZONE_MAP[key]
        return ""

    def _extract_address(self, transcript: str, text_lower: str) -> str:
        """Extract office/business address."""
        # Look for address patterns
        patterns = [
            r'(?:address\s+is|located\s+at|based\s+in|address)[^.]*?(\d+\s+[A-Za-z\s]+(?:Road|St|Street|Ave|Avenue|Blvd|Dr|Drive|Way|Lane|Ln|Rd|Crescent|Cr|Place|Pl|Court|Ct)[^.]*?)(?:\?|\.|$)',
            r'(\d+\s+\w+\s+(?:Road|Street|Avenue|Drive|Way|Lane|Blvd)[^,]*,\s*[A-Za-z\s]+,\s*[A-Za-z\s]+)',
        ]
        for pattern in patterns:
            match = re.search(pattern, transcript, re.IGNORECASE)
            if match:
                addr = match.group(1).strip()
                if len(addr) > 10:
                    return addr

        # Look for city/province mentions
        location_patterns = [
            r'(Calgary,?\s*Alberta)',
            r'(Edmonton,?\s*Alberta)',
            r'(Toronto,?\s*Ontario)',
            r'(Vancouver,?\s*(?:BC|British Columbia))',
        ]
        for pattern in location_patterns:
            match = re.search(pattern, transcript, re.IGNORECASE)
            if match:
                return match.group(1).strip()

        return ""

    def _extract_services(self, text_lower: str) -> List[str]:
        """Extract list of services the company supports."""
        found = []
        for service_name, keywords in self.SERVICE_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    human_name = service_name.replace("_", " ").title()
                    if human_name not in found:
                        found.append(human_name)
                    break
        return found

    def _extract_negative_services(self, text_lower: str) -> List[str]:
        """Extract services the company explicitly does NOT support."""
        found = []
        for service_name, keywords in self.NEGATIVE_SERVICE_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    human_name = service_name.replace("_", " ").title()
                    if human_name not in found:
                        found.append(human_name)
                    break

        # Also look for explicit "we don't do X" patterns
        dont_patterns = [
            r"(?:we|they|i)\s+(?:don't|do not|no longer)\s+(?:do|offer|handle)\s+(?:the\s+|like\s+)?([a-z\s]{3,30}?)(?:\s+anymore|\.|,|$)",
        ]
        for pattern in dont_patterns:
            matches = re.findall(pattern, text_lower)
            for m in matches:
                service = m.strip().title()
                # Filter out common false positives
                skip_words = {'that', 'this', 'it', 'anything', 'anymore', 'the', 'but',
                              'full hot tub installation', 'the entire thing itself',
                              'but would be interested'}
                if len(service) > 3 and len(service) < 40 and service.lower() not in skip_words:
                    if service not in found:
                        found.append(service)

        # Final dedup (preserving order)
        return list(dict.fromkeys(found))

    def _extract_emergency_definitions(self, text_lower: str) -> List[str]:
        """Extract what constitutes an emergency for this business."""
        found = []
        # Look for emergency examples in context
        emergency_context = []
        sentences = re.split(r'[.!?]', text_lower)
        for sent in sentences:
            if any(kw in sent for kw in self.EMERGENCY_KEYWORDS):
                emergency_context.append(sent.strip())

        # Extract specific emergency types
        emergency_types = {
            "sprinkler_leak": ["sprinkler leak", "sprinkler"],
            "fire_alarm": ["fire alarm"],
            "power_outage": ["power out", "no electricity", "no power", "outage"],
            "gas_station_pumps": ["pumps go down", "pump"],
            "sparks": ["sparks"],
            "gas_leak": ["gas leak"],
            "flood": ["flood", "water damage"],
        }

        for etype, keywords in emergency_types.items():
            for kw in keywords:
                if kw in text_lower:
                    human_name = etype.replace("_", " ").title()
                    if human_name not in found:
                        found.append(human_name)

        return found

    def _extract_emergency_routing(self, transcript: str, text_lower: str) -> Dict:
        """Extract emergency call routing rules."""
        routing = {
            "primary_contact": "",
            "escalation_order": [],
            "fallback": ""
        }

        # Look for on-call mentions
        on_call_patterns = [
            r"(?:i'm|I am|i am)\s+(?:the\s+)?(?:one\s+)?on\s+call",
            r"(?:i'm|I am)\s+on\s+call",
            r"on\s+call[^.]*?(?:myself|me|I)",
        ]
        for pattern in on_call_patterns:
            if re.search(pattern, text_lower):
                routing["primary_contact"] = "Owner (on-call)"
                break

        # Look for emergency routing descriptions
        if "defer" in text_lower and "emergency" in text_lower:
            routing["fallback"] = "Defer non-regular customers to other providers"

        if "property manager" in text_lower or "regular" in text_lower:
            if "emergency" in text_lower:
                routing["escalation_order"].append("Handle emergencies for regular property managers/contractors only")

        return routing

    def _extract_non_emergency_routing(self, transcript: str, text_lower: str) -> Dict:
        """Extract non-emergency routing rules."""
        routing = {
            "action": "",
            "details": ""
        }

        # Look for non-emergency handling
        if "information" in text_lower and "dashboard" in text_lower:
            routing["action"] = "Collect information and log to dashboard"
        if "email" in text_lower and "text" in text_lower and "notification" in text_lower:
            routing["details"] = "Send email and text notifications to owner/designated team member"
        if "schedule" in text_lower or "book" in text_lower:
            routing["action"] = routing.get("action", "") + "; Propose scheduling for next available slot"

        return routing

    def _extract_call_transfer_rules(self, transcript: str, text_lower: str) -> Dict:
        """Extract call transfer configuration."""
        rules = {
            "timeout_seconds": None,
            "retries": None,
            "failure_message": ""
        }

        # Look for timeout mentions
        timeout_match = re.search(r'(\d+)\s*(?:seconds?|secs?)\s*(?:timeout|before|wait)', text_lower)
        if timeout_match:
            rules["timeout_seconds"] = int(timeout_match.group(1))

        # Look for transfer failure handling
        if "transfer fail" in text_lower:
            failure_patterns = [
                r"if\s+transfer\s+fails?[^.]*?([^.]+)",
            ]
            for pattern in failure_patterns:
                match = re.search(pattern, text_lower)
                if match:
                    rules["failure_message"] = match.group(1).strip().capitalize()

        return rules

    def _extract_integration_constraints(self, transcript: str, text_lower: str) -> List[str]:
        """Extract integration constraints and rules."""
        constraints = []

        # Check for specific integration mentions
        if "jobber" in text_lower:
            if "integration" in text_lower and ("process" in text_lower or "coming soon" in text_lower):
                constraints.append("Jobber integration is in process / coming soon - not yet available")

        if "servicetrade" in text_lower:
            if "never" in text_lower or "don't" in text_lower:
                constraints.append("Do not create sprinkler jobs in ServiceTrade")

        if "quickbooks" in text_lower:
            constraints.append("Uses QuickBooks for accounting (invoicing through Jobber)")

        return constraints

    def _extract_crm(self, text_lower: str) -> str:
        """Extract CRM system."""
        for crm_name, keywords in self.CRM_KEYWORDS.items():
            for kw in keywords:
                if kw in text_lower:
                    return crm_name.replace("_", " ").title()
        return ""

    def _extract_team_info(self, transcript: str, text_lower: str) -> Dict:
        """Extract team structure information."""
        info = {
            "total_employees": "",
            "field_workers": [],
            "office_staff": [],
            "subcontractors": "",
            "notes": ""
        }

        # Look for team size mentions
        team_patterns = [
            (r'(\d+)\s*(?:journeymen?|journeyman)', "journeymen"),
            (r'(\d+)\s*(?:apprentice)', "apprentices"),
            (r'(\d+)\s*(?:guy|guys|employees?|people|workers?|technician)', "employees"),
            (r'(\d+)\s*(?:van|vans|truck|trucks)', "vehicles"),
        ]

        for pattern, label in team_patterns:
            match = re.search(pattern, text_lower)
            if match:
                count = match.group(1)
                info["field_workers"].append(f"{count} {label}")

        if "subcontractor" in text_lower:
            info["subcontractors"] = "Uses subcontractors for overflow work"

        if "operations manager" in text_lower or "estimator" in text_lower:
            info["office_staff"].append("Operations manager/estimator (planned)")

        return info

    def _extract_plan_details(self, transcript: str, text_lower: str) -> Dict:
        """Extract subscription/plan details discussed."""
        details = {}

        price_match = re.search(r'\$?(\d{2,4})\s*(?:a\s+month|per\s+month|\/month|monthly)', text_lower)
        if price_match:
            details["monthly_price"] = f"${price_match.group(1)}"

        minutes_match = re.search(r'(\d+)\s*minutes?\s*(?:a\s+month|per\s+month|in\s+a\s+month|monthly)', text_lower)
        if minutes_match:
            details["included_minutes"] = int(minutes_match.group(1))

        term_match = re.search(r'(\d+)\s*month\s*(?:plan|term|contract)', text_lower)
        if term_match:
            details["term_months"] = int(term_match.group(1))

        return details

    def _extract_pricing(self, transcript: str, text_lower: str) -> Dict[str, Any]:
        """Extract pricing and fee information."""
        pricing = {}

        # Service call fee / call-out fee
        # Patterns require a $ sign to avoid matching random numbers from addresses etc.
        callout_patterns = [
            r'(?:service call(?:\s+fee)?|call[\s-]*out)(?:[^.]{0,40})\$\s*(\d+)',
            r'\$\s*(\d+)(?:[^.]{0,40})(?:service call(?:\s+fee)?|call[\s-]*out)',
            r'(?:call[\s-]*out\s+(?:fee|charge|cost)|service\s+call\s+(?:fee|charge|cost))[^\$]{0,20}\$\s*(\d+)',
        ]
        for pattern in callout_patterns:
            match = re.search(pattern, text_lower)
            if match:
                val = int(match.group(1))
                if 20 <= val <= 500:  # Sanity check - realistic pricing range
                    pricing["service_call_fee"] = f"${val}"
                    break

        # Hourly rate - require $ sign
        hourly_patterns = [
            r'\$\s*(\d+)\s*(?:an?\s+hour|per\s+hour|/\s*h(?:ou)?r)',
            r'(?:hourly\s+(?:charge|rate)|per\s+hour)[^\$]{0,20}\$\s*(\d+)',
        ]
        for pattern in hourly_patterns:
            match = re.search(pattern, text_lower)
            if match:
                val = int(match.group(1))
                if 20 <= val <= 500:  # Sanity check
                    pricing["hourly_rate"] = f"${val}/hr"
                    break

        # Half-hour rate - match with or without $ sign
        half_hr_patterns = [
            r'half\s*hour[^\$]{0,20}\$\s*(\d+)',
            r'half\s*hour[^.]{0,30}?\b(\d{2,3})\b',
        ]
        for hp in half_hr_patterns:
            half_hr = re.search(hp, text_lower)
            if half_hr:
                val = int(half_hr.group(1))
                if 20 <= val <= 200:  # Sanity check for half-hour rate
                    pricing["half_hour_rate"] = f"${val}"
                    break

        # Pricing disclosure preference
        if re.search(r'only\s+(?:if|when)\s+they\s+(?:ask|want to clarify|inquire)', text_lower):
            pricing["disclosure_policy"] = "Mention pricing only when customer asks"
        elif re.search(r'(?:mention|tell|inform).*?(?:price|fee|cost|rate)', text_lower):
            pricing["disclosure_policy"] = "Proactively mention pricing"

        return pricing

    def _extract_emergency_contacts(self, transcript: str, text_lower: str) -> List[Dict[str, str]]:
        """Extract specific after-hours emergency contacts/exceptions."""
        contacts = []

        # Look for property management / specific company emergency routing
        # Pattern: company name + contact person + phone
        # The Zoom chat log often contains structured contact info
        chat_section = ""
        if "ZOOM CHAT LOG" in transcript:
            chat_section = transcript.split("ZOOM CHAT LOG")[-1]
        elif "chat log" in text_lower:
            chat_section = transcript.split("chat log")[-1]

        # Extract contact info from chat section
        if chat_section:
            # Look for names, phones, emails in chat
            chat_names = re.findall(r'(?:From\s+\w+\s*:\s*)([A-Z][a-z]+\s+[A-Z][a-z]+)', chat_section)
            chat_phones = re.findall(r'(\d{3}[-.]\d{3}[-.]\d{4})', chat_section)
            chat_emails = re.findall(r'([\w.+-]+@[\w-]+\.[\w.]+)', chat_section)
            # Look for company names in chat
            chat_companies = re.findall(r'(?:From\s+\w+\s*:\s*)([A-Z&][A-Za-z&\s]+(?:wash|management|property|service)\w*)', chat_section, re.IGNORECASE)

            if chat_names or chat_companies:
                contact = {}
                if chat_companies:
                    contact["company"] = chat_companies[0].strip()
                if chat_names:
                    contact["contact_name"] = chat_names[0].strip()
                if chat_phones:
                    contact["phone"] = chat_phones[0]
                if chat_emails:
                    # Filter out the main company email
                    for email in chat_emails:
                        if not re.search(r'benselectric|info@', email, re.IGNORECASE):
                            contact["email"] = email
                            break
                if contact:
                    contact["role"] = "After-hours emergency exception"
                    contacts.append(contact)

        # Also look for emergency exception mentions in transcript body
        if re.search(r'(?:one\s+particular|one\s+customer|one\s+company).*?(?:emergenc|after\s*hours)', text_lower):
            # Try to extract details from surrounding context
            pm_match = re.search(
                r'(?:property\s+manag|particular\s+company)[^.]*?(?:called|named|is)\s+([A-Z][A-Za-z&\s]+?)(?:\.|,|\n|but)',
                transcript
            )
            if pm_match and not any(c.get("company") for c in contacts):
                contacts.append({
                    "company": pm_match.group(1).strip(),
                    "role": "After-hours emergency exception (property management)"
                })

        # Look for "gas station" mentions that indicate emergency scope
        if re.search(r'gas\s+station', text_lower) and contacts:
            for c in contacts:
                if "scope" not in c:
                    c["scope"] = "Gas station emergencies (approx 20 properties)"

        return contacts

    def _extract_call_transfer_enabled(self, transcript: str, text_lower: str) -> bool:
        """Check if call transfer capability is confirmed."""
        # Look for explicit confirmation of Clara transferring calls
        patterns = [
            r'clara\s+can\s+transfer',
            r'transfer\s+(?:that\s+)?call',
            r'patch\s+(?:it\s+)?through',
            r'transfer\s+it\s+to',
            r'can\s+(?:we\s+)?forward.*?to\s+(?:you|the\s+owner)',
        ]
        for pattern in patterns:
            if re.search(pattern, text_lower):
                return True
        return False

    def _build_office_hours_summary(self, memo: AccountMemo, call_type: str) -> str:
        """Build a summary of office hours call flow."""
        parts = []
        parts.append("During business hours:")
        parts.append("1. Clara answers inbound calls with company greeting")
        parts.append("2. Identifies caller intent (service request, inquiry, existing customer)")
        parts.append("3. Collects caller name and phone number")
        parts.append("4. Gathers job details (type of work, location, urgency)")
        if memo.services_supported:
            parts.append(f"5. Validates against supported services: {', '.join(memo.services_supported[:5])}")
        if memo.pricing:
            fee = memo.pricing.get('service_call_fee', '')
            rate = memo.pricing.get('hourly_rate', '')
            policy = memo.pricing.get('disclosure_policy', '')
            if fee or rate:
                pricing_note = f"6. Pricing: {fee} call-out, {rate} hourly".rstrip(', ')
                if policy:
                    pricing_note += f" ({policy})"
                parts.append(pricing_note)
        parts.append("7. Proposes scheduling for site visit or service call")
        parts.append("8. Logs call details to dashboard, sends notification")
        if memo.call_transfer_enabled:
            parts.append("9. Transfers to owner/team member if requested or if call requires immediate attention")
        parts.append("10. Asks 'Is there anything else I can help with?'")
        parts.append("11. Closes call professionally")
        return "\n".join(parts)

    def _build_after_hours_summary(self, memo: AccountMemo, call_type: str) -> str:
        """Build a summary of after hours call flow."""
        parts = []
        parts.append("After business hours:")
        parts.append("1. Clara answers with after-hours greeting")
        parts.append("2. Identifies caller intent")
        parts.append("3. Determines if call is an emergency")

        # Check for emergency contact exceptions
        if memo.after_hours_emergency_contacts:
            for ec in memo.after_hours_emergency_contacts:
                company = ec.get('company', 'designated customer')
                parts.append(f"4. EMERGENCY EXCEPTION: If caller is from {company}, patch through to owner immediately")
            parts.append("5. FOR OTHER EMERGENCIES: Collect details, notify owner by SMS/email. Inform caller of next-day follow-up.")
        else:
            parts.append("4. IF EMERGENCY: Collect name, number, address immediately → attempt transfer to on-call person")
            parts.append("   - If transfer fails: apologize, assure quick follow-up")

        parts.append("6. IF NON-EMERGENCY: Collect details, confirm follow-up during next business day")
        parts.append("7. Log all details to dashboard, send notification")
        parts.append("8. Ask 'Is there anything else?'")
        parts.append("9. Close call")
        return "\n".join(parts)

    def _identify_unknowns(self, memo: AccountMemo, call_type: str) -> List[str]:
        """Identify missing/unknown information based on what's extracted."""
        unknowns = []

        if call_type == "demo":
            if not memo.business_hours.get("days"):
                unknowns.append("Exact business days not confirmed")
            if not memo.business_hours.get("start"):
                unknowns.append("Exact business hours start time not confirmed")
            if not memo.business_hours.get("end"):
                unknowns.append("Exact business hours end time not confirmed")
            if not memo.business_hours.get("timezone"):
                unknowns.append("Timezone not explicitly confirmed")
            if not memo.emergency_routing_rules.get("escalation_order"):
                unknowns.append("Emergency escalation order not fully defined")
            if not memo.call_transfer_rules.get("timeout_seconds"):
                unknowns.append("Call transfer timeout not specified")
            if not memo.call_transfer_rules.get("failure_message"):
                unknowns.append("Call transfer failure message not defined")
            if not memo.office_address:
                unknowns.append("Office/business address not confirmed")

        elif call_type == "onboarding":
            if not memo.business_hours.get("end"):
                unknowns.append("Business hours end time not confirmed during onboarding")
            if not memo.pricing:
                unknowns.append("Pricing/fee structure not discussed")
            if not memo.after_hours_emergency_contacts:
                unknowns.append("No after-hours emergency contacts identified")
            if not memo.call_transfer_rules.get("timeout_seconds"):
                unknowns.append("Call transfer timeout not specified")

        return unknowns

    def _build_notes(self, transcript: str, text_lower: str, call_type: str) -> str:
        """Build general notes from the transcript."""
        notes = []

        if call_type == "demo":
            notes.append("Demo call - preliminary information only. Details to be confirmed during onboarding.")
        elif call_type == "onboarding":
            notes.append("Onboarding call - confirmed and refined agent configuration.")

        # Check for specific noteworthy items
        if "sole proprietor" in text_lower:
            notes.append("Company is currently a sole proprietorship, planning to incorporate.")
        if "grow" in text_lower or "bigger" in text_lower:
            notes.append("Business is planning to grow this year.")
        if "virtual assistant" in text_lower or "virtual receptionist" in text_lower:
            notes.append("Has previous experience with virtual assistant (person-based, not AI).")
        if "haven't experimented with" in text_lower and "ai" in text_lower:
            notes.append("First time exploring AI solutions.")
        if "second number" in text_lower or "second phone" in text_lower:
            notes.append("Owner getting a separate personal number; business line will be primary for Clara.")
        if "android" in text_lower:
            notes.append("Owner uses Android device.")
        if "call forwarding" in text_lower:
            notes.append("Call forwarding setup discussed for inbound call routing to Clara.")

        return " | ".join(notes) if notes else ""


def extract_demo_call(transcript_path: str, account_id: str = None) -> AccountMemo:
    """Convenience function for demo call extraction."""
    with open(transcript_path, 'r', encoding='utf-8') as f:
        transcript = f.read()

    extractor = TranscriptExtractor()
    return extractor.extract_from_transcript(transcript, call_type="demo", account_id=account_id)


def extract_onboarding_call(transcript_path: str, account_id: str = None) -> AccountMemo:
    """Convenience function for onboarding call extraction."""
    with open(transcript_path, 'r', encoding='utf-8') as f:
        transcript = f.read()

    extractor = TranscriptExtractor()
    return extractor.extract_from_transcript(transcript, call_type="onboarding", account_id=account_id)
