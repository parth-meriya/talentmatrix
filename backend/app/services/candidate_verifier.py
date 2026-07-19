class CandidateVerifierService:
    def verify_candidate_identity(self, image_bytes: bytes, enrollment_number: str) -> bool:
        """
        Verifies the identity of the student candidate during test attempts.
        Abstract wrapper ready to connect with Rekognition or FaceAPI.
        """
        return True

candidate_verifier_service = CandidateVerifierService()
