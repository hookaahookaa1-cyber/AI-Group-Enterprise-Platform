"""Tests for voice draft safety and the Owner-only incoming call rule."""

import unittest

from group_operating_systems.mobile.voice_and_calls import (
    CallAuthorizationDenied,
    CallRequest,
    DirectoryPerson,
    OwnerCallPolicy,
    VoiceAddressingDraft,
    VoiceCommandDraftService,
    VoiceReviewStatus,
    VoiceTranscription,
)


class Transcriber:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def transcribe(self, *, internal_audio_ref, language_hint=None):
        self.calls.append((internal_audio_ref, language_hint))
        return self.result


class Interpreter:
    def __init__(self, result):
        self.result = result

    def interpret(self, *, transcript, language):
        return self.result


class Directory:
    def __init__(self, people):
        self.people = people
        self.queries = []

    def find_people(self, *, name_or_alias, business_id):
        self.queries.append((name_or_alias, business_id))
        return self.people.get(name_or_alias.casefold(), ())


def make_call(initiator, recipient, call_id="call-1"):
    return CallRequest(
        call_id=call_id,
        initiator_ref=initiator,
        recipient_ref=recipient,
        business_id="business-1",
        requested_at="2026-11-28T10:00:00+02:00",
        reason="Discuss an urgent commercial decision",
    )


class VoiceDraftTests(unittest.TestCase):
    def test_arabic_voice_is_transcribed_and_person_address_is_resolved(self):
        transcriber = Transcriber(VoiceTranscription("يا أحمد راجع العرض", "ar-EG", 0.97))
        interpreter = Interpreter(VoiceAddressingDraft(
            utterance="راجع العرض",
            addressed_person_name="Ahmed Mansour",
            confidence=0.94,
        ))
        directory = Directory({
            "ahmed mansour": (DirectoryPerson("employee:ceo-1", "Ahmed Mansour"),)
        })
        service = VoiceCommandDraftService(
            transcriber=transcriber, interpreter=interpreter, directory=directory
        )
        draft = service.draft(internal_audio_ref="audio:quarantine:1", business_id="business-1")
        self.assertEqual(draft.status, VoiceReviewStatus.READY_FOR_OWNER_REVIEW)
        self.assertEqual(draft.addressed_to_ref, "employee:ceo-1")
        self.assertTrue(draft.requires_owner_confirmation)
        self.assertEqual(transcriber.calls, [("audio:quarantine:1", "ar")])

    def test_low_confidence_requires_clarification(self):
        service = VoiceCommandDraftService(
            transcriber=Transcriber(VoiceTranscription("نص غير واضح", "ar", 0.42)),
            interpreter=Interpreter(VoiceAddressingDraft("نص غير واضح", confidence=0.99)),
            directory=Directory({}),
        )
        draft = service.draft(internal_audio_ref="audio:1", business_id="business-1")
        self.assertEqual(draft.status, VoiceReviewStatus.NEEDS_CLARIFICATION)
        self.assertIsNone(draft.addressed_to_ref)

    def test_ambiguous_addressed_person_requires_clarification(self):
        service = VoiceCommandDraftService(
            transcriber=Transcriber(VoiceTranscription("يا أحمد", "ar", 0.99)),
            interpreter=Interpreter(VoiceAddressingDraft(
                "راجع الملف", addressed_person_name="Ahmed", confidence=0.99
            )),
            directory=Directory({
                "ahmed": (
                    DirectoryPerson("employee:a", "Ahmed Ali"),
                    DirectoryPerson("employee:b", "Ahmed Hassan"),
                )
            }),
        )
        draft = service.draft(internal_audio_ref="audio:2", business_id="business-1")
        self.assertEqual(draft.status, VoiceReviewStatus.NEEDS_CLARIFICATION)
        self.assertIsNone(draft.addressed_to_ref)

    def test_mentioned_person_is_not_mistaken_for_addressed_recipient(self):
        service = VoiceCommandDraftService(
            transcriber=Transcriber(VoiceTranscription("أحمد قال كذا", "ar", 0.99)),
            interpreter=Interpreter(VoiceAddressingDraft(
                "راجع التقرير", mentioned_person_names=("Ahmed",), confidence=0.99
            )),
            directory=Directory({
                "ahmed": (DirectoryPerson("employee:a", "Ahmed Ali"),)
            }),
        )
        draft = service.draft(internal_audio_ref="audio:3", business_id="business-1")
        self.assertIsNone(draft.addressed_to_ref)
        self.assertEqual(draft.mentioned_person_refs, ("employee:a",))


class OwnerCallPolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = OwnerCallPolicy(owner_ref="principal:owner", ceo_ref="principal:ceo")

    def test_only_designated_ceo_can_call_owner(self):
        self.policy.authorize(
            make_call("principal:ceo", "principal:owner"),
            recipient_is_active_and_in_scope=True,
        )

    def test_other_employee_cannot_call_owner(self):
        with self.assertRaises(CallAuthorizationDenied):
            self.policy.authorize(
                make_call("principal:legal", "principal:owner"),
                recipient_is_active_and_in_scope=True,
            )

    def test_owner_can_call_active_colleague(self):
        self.policy.authorize(
            make_call("principal:owner", "principal:legal"),
            recipient_is_active_and_in_scope=True,
        )

    def test_non_owner_cannot_initiate_calls_to_other_employees(self):
        with self.assertRaises(CallAuthorizationDenied):
            self.policy.authorize(
                make_call("principal:legal", "principal:marketing"),
                recipient_is_active_and_in_scope=True,
            )

    def test_inactive_or_out_of_scope_recipient_is_denied(self):
        with self.assertRaises(CallAuthorizationDenied):
            self.policy.authorize(
                make_call("principal:owner", "principal:legal"),
                recipient_is_active_and_in_scope=False,
            )

    def test_owner_and_ceo_identity_configuration_must_be_distinct(self):
        with self.assertRaises(ValueError):
            OwnerCallPolicy(owner_ref="same", ceo_ref="same")


if __name__ == "__main__":
    unittest.main()


class VoiceIdentityProfileTests(unittest.TestCase):
    def test_each_person_can_have_a_distinct_stable_voice_profile(self):
        from group_operating_systems.mobile.voice_and_calls import VoiceIdentityProfile

        ceo_voice = VoiceIdentityProfile(
            principal_ref="employee:ceo",
            provider_voice_key="catalog:voice-male-01",
            locale="ar-EG",
            speaking_style="calm, confident, executive",
        )
        norhan_voice = VoiceIdentityProfile(
            principal_ref="employee:norhan",
            provider_voice_key="catalog:voice-female-04",
            locale="ar-EG",
            speaking_style="warm, clear, professional",
        )
        self.assertNotEqual(ceo_voice.provider_voice_key, norhan_voice.provider_voice_key)
        self.assertEqual(ceo_voice.locale, "ar-EG")
        self.assertEqual(norhan_voice.locale, "ar-EG")

    def test_speaking_rate_is_bounded(self):
        from group_operating_systems.mobile.voice_and_calls import VoiceIdentityProfile

        with self.assertRaises(ValueError):
            VoiceIdentityProfile(
                principal_ref="employee:ceo",
                provider_voice_key="catalog:voice-01",
                locale="ar-EG",
                speaking_rate=2.0,
            )
