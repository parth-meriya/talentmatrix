from app.database.connection import Base
from app.models.user import User
from app.models.institute import Institute, InstituteAdmin
from app.models.student import Student, Department, Project, Skill
from app.models.resume import Resume
from app.models.assessment import Assessment, Question, Option, Score
from app.models.log import ActivityLog, AuditLog, Notification, Setting, Subscription
from app.models.company import Company, CompanyUser, JobPost, JobApplication, HiringPipelineStage, AICandidateMatch
from app.models.company_code import CompanyRegistrationCode
from app.models.enterprise import (
    CompanyDocument, TalentPool, TalentPoolCandidate, InterviewFeedback,
    RecruitmentEvent, ChatMessage, DigitalOffer, FraudRiskLog, SystemAuditLog
)
from app.models.security import (
    UserLoginSession,
    UserPasswordHistory,
    SecurityAuditLog
)
from app.models.workflow import (
    PlacementDrive,
    PlacementApplication,
    Interview,
    ResumeReview,
    VerificationScore,
    VerificationHistory
)
from app.models.learning import (
    CareerInsight,
    AIRecommendation,
    LearningPath,
    LearningModule,
    LearningLesson,
    LearningProgress,
    StudentGamification,
    AchievementBadge,
    StudentGoal
)
