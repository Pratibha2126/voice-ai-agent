import unittest
from agents.calling_agent import CallingAgent
from agents.detail_agent import DetailAgent
from agents.decision_agent import DecisionAgent
from database.postgres import BookingRepository
from database.mongo import ConversationLogger
from graph.workflow import build_graph

class EightAssignmentScenarios(unittest.TestCase):
    def setUp(self):
        self.call = CallingAgent()
        self.details = DetailAgent()

    def test_01_appointment_confirmation(self):
        self.assertEqual(self.call.handle("yes").status, "confirmed")

    def test_02_cancellation(self):
        self.assertEqual(self.call.handle("no").action, "cancel")

    def test_03_rescheduling(self):
        self.assertEqual(self.call.handle("reschedule").status, "reschedule_requested")

    def test_04_wrong_key_reprompt(self):
        self.assertEqual(self.call.handle("9").action, "reprompt")

    def test_05_no_answer_retry(self):
        self.assertEqual(self.call.handle(None).action, "retry")

    def test_06_bilingual_detail_collection(self):
        d = self.details.collect({"customer_name":"Pratibha","phone":"9000000000","appliance":"AC","problem":"पानी टपक रहा है",
            "address":"Pune","landmark":"मंदिर के पास","preferred_slot":"सुबह 10 बजे"}, "hi")
        self.assertEqual(d.language, "hi")
        self.assertEqual(self.details.missing_fields(d), [])

    def test_07_technician_assignment_and_waitlist(self):
        agent = DecisionAgent()
        self.assertEqual(agent.decide("AC", "not cooling").status, "assigned")
        self.assertEqual(agent.decide("AC", "noise").status, "waitlisted")

    def test_08_urgent_escalation_and_graph_booking(self):
        decision = DecisionAgent().decide("AC", "smoke", urgent=True)
        self.assertTrue(decision.escalated)
        repo, logger = BookingRepository(), ConversationLogger()
        graph = build_graph(repo, logger)
        result = graph.invoke({"request":{"customer_name":"Demo","phone":"9000000000",
            "language":"en","details":{"appliance":"AC","problem":"Not cooling",
            "address":"Pune","landmark":"Market","preferred_slot":"Tomorrow morning"}}})
        self.assertIn("Booking #", result["response"])
        self.assertEqual(len(repo.list_all()), 1)

if __name__ == "__main__":
    unittest.main()
