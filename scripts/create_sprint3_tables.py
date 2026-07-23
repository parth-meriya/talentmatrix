import sys
import os
sys.path.append("backend")
from app.database.connection import engine
from sqlalchemy import text

ddl = """
CREATE TABLE IF NOT EXISTS career_insights (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    career_summary TEXT,
    strengths JSONB,
    weaknesses JSONB,
    skill_gaps JSONB,
    ats_issues JSONB,
    missing_projects JSONB,
    missing_certifications JSONB,
    placement_eligibility_count INTEGER DEFAULT 0,
    career_readiness_score FLOAT DEFAULT 0.0,
    readiness_badge VARCHAR DEFAULT 'Needs Improvement',
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_career_insights_student_id ON career_insights(student_id);

CREATE TABLE IF NOT EXISTS ai_recommendations (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    category VARCHAR NOT NULL,
    title VARCHAR NOT NULL,
    description TEXT,
    priority VARCHAR DEFAULT 'medium',
    difficulty VARCHAR DEFAULT 'Intermediate',
    action_url VARCHAR,
    reason TEXT,
    is_completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_ai_recommendations_student_id ON ai_recommendations(student_id);

CREATE TABLE IF NOT EXISTS learning_paths (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    skill_name VARCHAR NOT NULL,
    category VARCHAR DEFAULT 'Programming',
    target_role VARCHAR DEFAULT 'Full-Stack Engineer',
    difficulty VARCHAR DEFAULT 'Intermediate',
    total_modules INTEGER DEFAULT 0,
    completed_modules INTEGER DEFAULT 0,
    progress_percentage FLOAT DEFAULT 0.0,
    status VARCHAR DEFAULT 'in_progress',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_learning_paths_student_id ON learning_paths(student_id);

CREATE TABLE IF NOT EXISTS learning_modules (
    id SERIAL PRIMARY KEY,
    path_id INTEGER NOT NULL REFERENCES learning_paths(id) ON DELETE CASCADE,
    title VARCHAR NOT NULL,
    description TEXT,
    order_index INTEGER DEFAULT 1,
    is_unlocked BOOLEAN DEFAULT FALSE,
    is_completed BOOLEAN DEFAULT FALSE,
    xp_reward INTEGER DEFAULT 50
);
CREATE INDEX IF NOT EXISTS ix_learning_modules_path_id ON learning_modules(path_id);

CREATE TABLE IF NOT EXISTS learning_lessons (
    id SERIAL PRIMARY KEY,
    module_id INTEGER NOT NULL REFERENCES learning_modules(id) ON DELETE CASCADE,
    title VARCHAR NOT NULL,
    content_type VARCHAR DEFAULT 'article',
    description TEXT,
    resource_url VARCHAR,
    duration_minutes INTEGER DEFAULT 15,
    order_index INTEGER DEFAULT 1
);
CREATE INDEX IF NOT EXISTS ix_learning_lessons_module_id ON learning_lessons(module_id);

CREATE TABLE IF NOT EXISTS learning_progress (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    lesson_id INTEGER NOT NULL REFERENCES learning_lessons(id) ON DELETE CASCADE,
    is_completed BOOLEAN DEFAULT TRUE,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_learning_progress_student_id ON learning_progress(student_id);

CREATE TABLE IF NOT EXISTS student_gamification (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL UNIQUE REFERENCES students(id) ON DELETE CASCADE,
    xp_points INTEGER DEFAULT 100,
    level INTEGER DEFAULT 1,
    streak_days INTEGER DEFAULT 1,
    last_active_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_student_gamification_student_id ON student_gamification(student_id);

CREATE TABLE IF NOT EXISTS achievement_badges (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title VARCHAR NOT NULL,
    description TEXT,
    badge_icon VARCHAR DEFAULT '🏆',
    category VARCHAR DEFAULT 'Learning',
    earned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_achievement_badges_student_id ON achievement_badges(student_id);

CREATE TABLE IF NOT EXISTS student_goals (
    id SERIAL PRIMARY KEY,
    student_id INTEGER NOT NULL REFERENCES students(id) ON DELETE CASCADE,
    title VARCHAR NOT NULL,
    goal_type VARCHAR DEFAULT 'daily',
    target_count INTEGER DEFAULT 1,
    completed_count INTEGER DEFAULT 0,
    is_completed BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_student_goals_student_id ON student_goals(student_id);
"""

with engine.connect() as conn:
    conn.execute(text(ddl))
    conn.commit()
    print("SUCCESS! Created all Sprint 3 database tables in PostgreSQL.")
