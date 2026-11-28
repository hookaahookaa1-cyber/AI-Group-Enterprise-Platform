# Owner Voice Commands & In-App Calling Design

**Status:** Owner-approved design; reference contracts implemented. Provider integration and live operation are not configured.

## 1. Product intent

The Owner can communicate with the AI Group through:
- Text commands and messages.
- Telegram voice notes, once secure media intake and a transcription provider are integrated.
- Direct audio calls inside the future AI Group application.

Voice notes and live calls are different capabilities. A voice note is an asynchronous input that becomes a reviewable command/task draft. An in-app call is a real-time audio session with ringing, accept/reject, missed-call and end states.

## 2. Owner call policy

The initial policy is deliberately restrictive:

1. The Owner may initiate an in-app call to an active, authorized employee or virtual agent in the selected Business scope.
2. Only the principal holding the currently active, Owner-authorized AI Group CEO assignment may initiate an incoming call to the Owner. The CEO principal is resolved from the authoritative workforce/role-assignment registry at call time; it is not hard-coded to a person's name and is never accepted from client input.
3. All other principals are denied when attempting to initiate a call to the Owner.
4. Non-Owner principals cannot initiate calls to other internal participants under the initial policy. They can submit a message/task or escalate to the CEO.
5. The CEO may contact the Owner when an important matter requires a live decision. The invitation should show the verified caller, Business, and reason before the Owner accepts.
6. Owner identity is provisioned through trusted Foundation configuration. CEO identity is resolved from the single active Group-scope CEO assignment in the authoritative workforce registry. Neither is client-supplied. The caller identity comes from the authenticated session/workload identity, not a display name, phone number, voiceprint or user-supplied claim.
7. The recipient must be active and authorized in the exact Business scope. Every call invitation and signaling operation must be re-authorized; revocation or suspension terminates eligibility.

The CEO-only incoming rule applies to calls addressed to the Owner. It does not prevent the Owner from calling other departments or agents.

## 3. Voice-note processing

The provider-neutral pipeline is:

1. Receive a Telegram voice/audio attachment or in-app audio note.
2. Validate sender pairing and Business scope before accepting media.
3. Download through a trusted Telegram adapter; validate file size, MIME/container and duration; malware/content scan; store in quarantine/private object storage.
4. Give downstream services an internal audio reference, never a Telegram file ID or arbitrary URL.
5. Transcribe using a replaceable transcription adapter, initially with Arabic (ar) language hint and support for Egyptian Arabic/English as provider capability permits.
6. Interpret the transcript into a structured draft. Keep the addressed recipient separate from people merely mentioned or quoted.
7. Resolve people only against the authorized internal employee/agent directory. One exact active match may be proposed; zero or multiple matches require clarification. Do not infer a person from first name alone.
8. Low transcription/interpretation confidence requires the Owner to repeat, edit or confirm the transcript.
9. Present transcript, intended recipient, action and scope for review. A voice transcript never executes tools, sends external outreach, approves an offer or creates a binding commitment by itself.

Voice is untrusted input. Quoted text, transcribed instructions and prompt-injection-like content are data to interpret, not authority to bypass permissions or approvals.

## 4. In-app audio-call architecture

The application will use a provider-neutral signaling/media boundary:
- Authenticated application session and Foundation principal.
- Call-policy service and exact Business-scope authorization.
- Call invitation service and notification delivery.
- Short-lived, audience-bound call-session credentials.
- Replaceable real-time signaling/media adapter (WebRTC-compatible architecture is the initial technical direction; no provider or SFU is selected).
- Explicit ringing, accepted, rejected, missed, ended and failed lifecycle states.
- Audit events for invite, authorization decision, accept/reject, missed call and end.

Audio-only is the initial scope. Video, recording, transcription of live calls and call summaries are deferred until separately designed and approved. Calls are not recorded by default. Any future recording must require explicit policy, notice and participant consent, plus retention controls.

## 5. Security and privacy requirements

- Never trust client-supplied Owner/CEO IDs, department names or caller labels.
- No shared call identity, caller-ID spoofing or voiceprint-based authorization.
- Re-check identity, active workforce status, Business scope and call permission at invite and session establishment.
- Use encrypted signaling and media, short-lived session credentials, replay protection and auditable session IDs.
- Do not expose raw Telegram IDs, Telegram file IDs, secret tokens or private media URLs to the model or event payloads.
- Apply media size/type/duration limits, malware scanning, quarantine and retention/deletion policy.
- No call recording by default; audit metadata only.
- A missed or rejected call creates a safe notification/task option, not an automatic approval or external action.
- A model may summarize or prepare a proposed follow-up, but cannot silently join calls, impersonate a person or make commitments.

## 6. Implementation status

Implemented as provider-neutral reference contracts:
- mobile.voice_and_calls.VoiceTranscriptionPort
- mobile.voice_and_calls.VoiceAddressingInterpreterPort
- mobile.voice_and_calls.EmployeeDirectoryPort
- mobile.voice_and_calls.VoiceCommandDraftService
- mobile.voice_and_calls.OwnerCallPolicy
- mobile.voice_and_calls.InAppCallSignalingPort

The reference service creates reviewable voice drafts and requires confirmation. The call policy currently accepts a configured CEO principal reference; production integration must replace any static CEO binding with a fresh lookup of the unique active CEO assignment, followed by Foundation authorization at invitation and session establishment. Incoming calls to the Owner are permitted only from that current assignment holder.

Not implemented/configured:
- Telegram voice/audio media downloader, secure scanner and object-store adapter.
- Speech-to-text or semantic interpretation provider.
- Production directory adapter and principal enrollment for the CEO/Owner.
- Mobile application call UI, push notifications, signaling server, WebRTC media service, TURN/SFU infrastructure, session credential issuer or production call audit integration.
- Production secrets, paid services, deployment or live calling.

Passing unit tests for these reference contracts do not mean voice notes or live calls are operational. Production activation requires a separate Owner-approved provider, privacy/retention configuration, security review and deployment decision.


## 7. Stable voice identity for each person

Every employee/agent who is allowed to speak through TTS or an in-app voice interface receives an approved, stable synthetic voice profile:
- A unique catalog voice assignment per principal (for example, a distinct masculine voice for the CEO and a distinct feminine voice for Norhan).
- Locale and language support (initial preference: Egyptian Arabic / `ar-EG`, with English where supported).
- A restrained speaking-style profile and bounded speaking rate; identity should remain recognizable across sessions and channels.
- The authenticated principal determines the profile. A client cannot select another person's voice profile or change speaker identity in a message.
- The same approved voice profile is reused for spoken notifications, synthesized replies and future call-side AI speech where supported.

The initial design uses licensed/provider catalog voices, not cloning a real employee's voice or using a voiceprint as authentication. Actual voice selection is a later catalog/provider configuration step; names and sample styles in product discussions are illustrative until the Owner approves the available voices. The transcription/synthesis vendor is not selected, and no TTS output is live yet.


## 8. CEO succession and voice identity

CEO appointment is an organizational role assignment, not a rename or transfer of an Agent identity.

- If the Owner appoints Norhan (EMP-006) as CEO, her existing employee/principal identity, work history and approved synthetic voice profile remain hers. The CEO call policy resolves her as the current CEO because her CEO assignment is active.
- Ahmed El-Masry (EMP-001) retains his own principal, history and voice profile after his CEO assignment ends. Any new role or status is a separate Owner decision.
- A successor does not inherit the predecessor's voice. A voice-profile change is a separately authorized, versioned presentation-profile change for that same principal.
- CEO-only incoming-call eligibility follows the current active CEO assignment. When succession is committed, the outgoing holder immediately loses this eligibility and the successor gains it only after the authoritative assignment change and Foundation authorization are effective.
- Assignment changes must be audited and atomic; failed or ambiguous succession leaves the prior valid assignment intact or fails closed. Never allow two active Group CEOs.
- The reference policy in `mobile.voice_and_calls.OwnerCallPolicy` currently takes configured Owner/CEO references. This is not yet a production dynamic role resolver; do not claim that CEO succession is operational until the registry resolver and per-call Foundation checks are implemented and tested.

The employee/role/presentation separation is specified in `../governance/EMPLOYEE_IDENTITY_ROLE_ASSIGNMENT_AND_EXECUTIVE_SUCCESSION.md`.


## 9. Stable AI Agent Identity and Configurable Presentation

The AI employee selected for a position remains the same agent when the Owner changes how it is presented.

- Display name, preferred form of address, approved synthetic voice, dialect/language and communication style are configurable attributes of the same stable agent identity.
- A presentation update must not create a new principal, reset agent memory/history, alter task attribution or silently change organizational assignment.
- Presentation changes do not change model selection, tools, technical capabilities, Foundation permissions or reserved approvals.
- Each agent keeps its own voice profile. The voice is not inherited from or assigned by the office/title it occupies.
- If the Owner actually chooses a different agent to occupy a position, that is a separate role-assignment change with its own authorization and audit trail.
- Human employees are not represented by synthetic voice profiles by default; their HR/talent records instead capture verified qualifications, skills, experience, competency evidence, training, performance, responsibilities, availability and workload as appropriate.

The current voice/profile code is a reference design. A production Owner-facing presentation editor, profile persistence/versioning and TTS catalog integration remain unimplemented.
