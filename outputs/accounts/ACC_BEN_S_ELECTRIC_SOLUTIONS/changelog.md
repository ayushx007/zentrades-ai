# Changelog: ACC_BEN_S_ELECTRIC_SOLUTIONS
## v1 → v2
**Generated:** 2026-03-04T15:21:01.750106+00:00

### Changes

#### 1. `after_hours_emergency_contacts` — modified
- **Previous:** []
- **Updated:** [{"company": "G&M Pressure washing", "contact_name": "Shelley Manley", "phone": "403-870-8494", "email": "gm_pressurewash@yahoo.ca", "role": "After-hours emergency exception", "scope": "Gas station emergencies (approx 20 properties)"}]
- **Items Added:** [{"company": "G&M Pressure washing", "contact_name": "Shelley Manley", "phone": "403-870-8494", "email": "gm_pressurewash@yahoo.ca", "role": "After-hours emergency exception", "scope": "Gas station emergencies (approx 20 properties)"}]
- **Reason:** Updated from onboarding data

#### 2. `after_hours_flow_summary` — modified
- **Previous:** After business hours:
1. Clara answers with after-hours greeting
2. Identifies caller intent
3. Determines if call is an emergency
4. IF EMERGENCY: Collect name, number, address immediately → attempt transfer to on-call person
   - If transfer fails: apologize, assure quick follow-up
6. IF NON-EMERGENCY: Collect details, confirm follow-up during next business day
7. Log all details to dashboard, send notification
8. Ask 'Is there anything else?'
9. Close call
- **Updated:** After business hours:
1. Clara answers with after-hours greeting
2. Identifies caller intent
3. Determines if call is an emergency
4. EMERGENCY EXCEPTION: If caller is from G&M Pressure washing, patch through to owner immediately
5. FOR OTHER EMERGENCIES: Collect details, notify owner by SMS/email. Inform caller of next-day follow-up.
6. IF NON-EMERGENCY: Collect details, confirm follow-up during next business day
7. Log all details to dashboard, send notification
8. Ask 'Is there anything else?'
9. Close call
- **Reason:** Updated from onboarding data

#### 3. `business_hours.days` — modified
- **Previous:** []
- **Updated:** ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
- **Items Added:** ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
- **Reason:** Updated from onboarding data

#### 4. `business_hours.end` — modified
- **Updated:** 4:30 PM
- **Reason:** Updated from onboarding data

#### 5. `contact_email` — modified
- **Previous:** Ben@Benselectricsolutionsteam.com
- **Updated:** info@benselectricsolutionsteam.com
- **Reason:** Updated from onboarding data

#### 6. `notes` — modified
- **Previous:** Demo call - preliminary information only. Details to be confirmed during onboarding. | Company is currently a sole proprietorship, planning to incorporate. | Business is planning to grow this year. | Has previous experience with virtual assistant (person-based, not AI). | First time exploring AI solutions.
- **Updated:** Onboarding call - confirmed and refined agent configuration. | Owner getting a separate personal number; business line will be primary for Clara. | Owner uses Android device. | Call forwarding setup discussed for inbound call routing to Clara. | Onboarding data applied.
- **Reason:** Updated from onboarding data

#### 7. `office_hours_flow_summary` — modified
- **Previous:** During business hours:
1. Clara answers inbound calls with company greeting
2. Identifies caller intent (service request, inquiry, existing customer)
3. Collects caller name and phone number
4. Gathers job details (type of work, location, urgency)
5. Validates against supported services: Electrical, Outlet Replacement, Aluminum Wiring, Ev Charger, Hot Tub Electrical
7. Proposes scheduling for site visit or service call
8. Logs call details to dashboard, sends notification
9. Transfers to owner/team member if requested or if call requires immediate attention
10. Asks 'Is there anything else I can help with?'
11. Closes call professionally
- **Updated:** During business hours:
1. Clara answers inbound calls with company greeting
2. Identifies caller intent (service request, inquiry, existing customer)
3. Collects caller name and phone number
4. Gathers job details (type of work, location, urgency)
5. Validates against supported services: Service Calls
6. Pricing: $115 call-out, $90/hr hourly (Mention pricing only when customer asks)
7. Proposes scheduling for site visit or service call
8. Logs call details to dashboard, sends notification
9. Transfers to owner/team member if requested or if call requires immediate attention
10. Asks 'Is there anything else I can help with?'
11. Closes call professionally
- **Reason:** Updated from onboarding data

#### 8. `plan_details.term_months` — added
- **Updated:** 12
- **Reason:** New field from onboarding

#### 9. `pricing.disclosure_policy` — modified
- **Previous:** Proactively mention pricing
- **Updated:** Mention pricing only when customer asks
- **Reason:** Updated from onboarding data

#### 10. `pricing.half_hour_rate` — added
- **Updated:** $40
- **Reason:** New field from onboarding

#### 11. `pricing.hourly_rate` — added
- **Updated:** $90/hr
- **Reason:** New field from onboarding

#### 12. `pricing.service_call_fee` — added
- **Updated:** $115
- **Reason:** New field from onboarding

#### 13. `questions_or_unknowns` — modified
- **Previous:** ["Exact business days not confirmed", "Exact business hours end time not confirmed", "Call transfer timeout not specified", "Call transfer failure message not defined"]
- **Updated:** ["Call transfer timeout not specified", "Call transfer failure message not defined"]
- **Items Removed:** ["Exact business days not confirmed", "Exact business hours end time not confirmed"]
- **Reason:** Updated from onboarding data

#### 14. `services_not_supported` — modified
- **Previous:** ["Gemstone Lights", "Pool Installation"]
- **Updated:** ["Gemstone Lights", "Pool Installation", "Emergency Calls"]
- **Items Added:** ["Emergency Calls"]
- **Reason:** Updated from onboarding data
