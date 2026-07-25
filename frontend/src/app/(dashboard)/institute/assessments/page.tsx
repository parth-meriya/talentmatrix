"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

interface OptionInput {
  option_text: string;
  is_correct: boolean;
}

interface QuestionInput {
  question_text: string;
  points: number;
  options: OptionInput[];
}

export default function FacultyAssessmentsPage() {
  const { token } = useAuth();
  const [assessments, setAssessments] = useState<any[]>([]);
  const [students, setStudents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [generatingAI, setGeneratingAI] = useState(false);
  const [message, setMessage] = useState<{ type: "success" | "error"; text: string } | null>(null);

  // Analytics View Modal
  const [analyticsData, setAnalyticsData] = useState<any | null>(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);

  // Gemini AI Prompting & Selection States
  const [customPrompt, setCustomPrompt] = useState("");
  const [selectedStudentForAI, setSelectedStudentForAI] = useState<string>("");
  const [aiNumQuestions, setAiNumQuestions] = useState<number>(10);

  // Creation States
  const [creating, setCreating] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("Technical");
  const [instructions, setInstructions] = useState("");
  const [timeLimit, setTimeLimit] = useState(30);
  const [cutoff, setCutoff] = useState(60.0);
  const [targetType, setTargetType] = useState<"all" | "selected">("all");
  const [targetStudentIds, setTargetStudentIds] = useState<number[]>([]);
  const [questions, setQuestions] = useState<QuestionInput[]>([]);

  const fetchAssessmentsAndStudents = async () => {
    try {
      setLoading(true);
      const testData = await api.getAssessmentsList();
      const studentData = await api.getInstituteStudents();
      setAssessments(testData || []);
      setStudents(studentData || []);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchAssessmentsAndStudents();
    }
  }, [token]);

  const handleGenerateAIAssessment = async () => {
    setMessage(null);
    setGeneratingAI(true);
    try {
      const studentIdNum = selectedStudentForAI ? parseInt(selectedStudentForAI) : undefined;
      const generated = await api.generateAssessmentFromResume({
        custom_prompt: customPrompt,
        student_id: studentIdNum,
        num_questions: aiNumQuestions
      });

      setTitle(generated.suggested_title || "AI Placement Assessment");
      setDescription(generated.suggested_description || "Auto-generated placement evaluation.");
      setTimeLimit(generated.suggested_time_limit || 30);
      setQuestions(generated.questions || []);

      if (studentIdNum) {
        setTargetType("selected");
        setTargetStudentIds([studentIdNum]);
      } else {
        setTargetType("all");
        setTargetStudentIds([]);
      }

      setCreating(true);
      setMessage({ type: "success", text: "✨ Gemini AI successfully constructed customized assessment questions!" });
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to generate AI assessment." });
    } finally {
      setGeneratingAI(false);
    }
  };

  const openAnalytics = async (assessmentId: number) => {
    setLoadingAnalytics(true);
    setAnalyticsData(null);
    try {
      const data = await api.getAssessmentAnalytics(assessmentId);
      setAnalyticsData(data);
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to load assessment analytics." });
    } finally {
      setLoadingAnalytics(false);
    }
  };

  const handleDeleteAssessment = async (id: number, titleStr: string) => {
    if (!confirm(`Are you sure you want to delete the assessment '${titleStr}'? This action cannot be undone.`)) {
      return;
    }
    setMessage(null);
    try {
      await api.deleteAssessment(id);
      setMessage({ type: "success", text: `Assessment '${titleStr}' deleted successfully!` });
      await fetchAssessmentsAndStudents();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to delete assessment." });
    }
  };

  const handleAddQuestion = () => {
    setQuestions([
      ...questions,
      {
        question_text: "",
        points: 1,
        options: [
          { option_text: "", is_correct: true },
          { option_text: "", is_correct: false },
          { option_text: "", is_correct: false },
          { option_text: "", is_correct: false }
        ]
      }
    ]);
  };

  const handleQuestionTextChange = (qIndex: number, text: string) => {
    const updated = [...questions];
    updated[qIndex].question_text = text;
    setQuestions(updated);
  };

  const handleOptionTextChange = (qIndex: number, oIndex: number, text: string) => {
    const updated = [...questions];
    updated[qIndex].options[oIndex].option_text = text;
    setQuestions(updated);
  };

  const handleOptionCorrectChange = (qIndex: number, oIndex: number) => {
    const updated = [...questions];
    updated[qIndex].options.forEach((opt, idx) => {
      opt.is_correct = idx === oIndex;
    });
    setQuestions(updated);
  };

  const handleRemoveQuestion = (qIndex: number) => {
    setQuestions(questions.filter((_, idx) => idx !== qIndex));
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title) {
      setMessage({ type: "error", text: "Please enter an assessment title." });
      return;
    }
    if (questions.length === 0) {
      setMessage({ type: "error", text: "Assessment must contain at least one question." });
      return;
    }

    setMessage(null);
    try {
      await api.createAssessment({
        title,
        description,
        category,
        instructions,
        time_limit: timeLimit,
        pass_cutoff_percentage: cutoff,
        is_published: true,
        target_type: targetType,
        target_student_ids: targetType === "selected" ? targetStudentIds : [],
        questions
      });

      setMessage({ type: "success", text: `Assessment '${title}' created & published to students!` });
      setCreating(false);
      setTitle("");
      setDescription("");
      setInstructions("");
      setQuestions([]);
      await fetchAssessmentsAndStudents();
    } catch (err: any) {
      setMessage({ type: "error", text: err.message || "Failed to create assessment." });
    }
  };

  return (
    <div className="space-y-8 pb-12">
      {/* Toast Alert */}
      {message && (
        <div className={`p-4 rounded-2xl border flex items-center justify-between text-sm ${
          message.type === "success" ? "bg-emerald-950/40 border-emerald-500/40 text-emerald-300" : "bg-red-950/40 border-red-500/40 text-red-300"
        }`}>
          <p className="font-medium">{message.text}</p>
          <button onClick={() => setMessage(null)} className="text-xs font-bold">✕</button>
        </div>
      )}

      {/* Header */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">📝 Assessment Center & Question Bank</h1>
          <p className="text-xs text-slate-400 mt-1">Design technical & aptitude assessments, construct custom test banks, or use Gemini AI for instant generation.</p>
        </div>
        <button
          onClick={() => {
            setCreating(!creating);
            if (!creating && questions.length === 0) handleAddQuestion();
          }}
          className="px-6 py-3 rounded-2xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer flex items-center gap-2 self-start md:self-auto"
        >
          <span>{creating ? "✕ Close Builder" : "➕ Create New Assessment"}</span>
        </button>
      </div>

      {/* Gemini AI Test Generator Panel */}
      <div className="bg-gradient-to-br from-purple-950/40 via-slate-900/80 to-indigo-950/40 border border-purple-500/30 rounded-3xl p-6 space-y-4">
        <div className="flex items-center gap-2">
          <span className="text-xl">✨</span>
          <h3 className="text-sm font-extrabold text-purple-300 uppercase tracking-wider">Gemini AI Test Generation Suite</h3>
        </div>
        <p className="text-xs text-slate-400">Generate structured test questions from custom prompt topics or directly from a candidate student resume.</p>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <input
            type="text"
            value={customPrompt}
            onChange={(e) => setCustomPrompt(e.target.value)}
            placeholder="Prompt e.g., 'Aptitude & System Design'"
            className="md:col-span-2 bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-purple-500"
          />

          <input
            type="number"
            min={1}
            max={50}
            value={aiNumQuestions}
            onChange={(e) => setAiNumQuestions(Math.max(1, parseInt(e.target.value) || 1))}
            placeholder="Questions (e.g. 7, 12, 25)"
            className="bg-slate-950 border border-slate-800 rounded-xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500 font-mono"
            title="Question Quantity (Enter any number)"
          />

          <select
            value={selectedStudentForAI}
            onChange={(e) => setSelectedStudentForAI(e.target.value)}
            className="bg-slate-950 border border-slate-800 rounded-xl px-3 py-2.5 text-xs text-white focus:outline-none focus:border-purple-500 cursor-pointer"
          >
            <option value="">🎯 All Candidates</option>
            {students.map((st) => (
              <option key={st.id} value={st.id}>
                👤 {st.full_name} ({st.enrollment_number})
              </option>
            ))}
          </select>
        </div>

        <button
          disabled={generatingAI}
          onClick={handleGenerateAIAssessment}
          className="w-full md:w-auto px-6 py-2.5 rounded-xl bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold transition-all shadow-md shadow-purple-950/40 flex items-center justify-center gap-2 cursor-pointer disabled:opacity-50"
        >
          <span>{generatingAI ? "⚙️ Gemini AI Generating Questions..." : "🚀 Construct Assessment with Gemini AI"}</span>
        </button>
      </div>

      {/* Manual Builder Modal / Section */}
      {creating && (
        <form onSubmit={handleCreateSubmit} className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 md:p-8 space-y-6">
          <h3 className="text-lg font-bold text-white border-b border-slate-800 pb-3">⚙️ Configure Assessment Settings</h3>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
            <div className="space-y-1 lg:col-span-2">
              <label className="font-bold text-slate-300">Assessment Title *</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g. Technical Coding & System Design Assessment"
                className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="space-y-1">
              <label className="font-bold text-slate-300">Category Type</label>
              <select
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500 cursor-pointer"
              >
                <option value="Technical">💻 Technical Test</option>
                <option value="Aptitude">🧠 Aptitude & Reasoning</option>
                <option value="Coding">⚡ Coding Arena</option>
                <option value="MCQ">📝 General MCQ</option>
                <option value="Practice Test">🎯 Practice Test</option>
                <option value="Subject Wise">📚 Subject Wise</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="font-bold text-slate-300">Time Limit (Minutes)</label>
              <input
                type="number"
                min={5}
                max={180}
                value={timeLimit}
                onChange={(e) => setTimeLimit(parseInt(e.target.value) || 30)}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="space-y-1 lg:col-span-2">
              <label className="font-bold text-slate-300">Description</label>
              <input
                type="text"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Brief assessment overview..."
                className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
              />
            </div>

            <div className="space-y-1 lg:col-span-2">
              <label className="font-bold text-slate-300">Pass Cutoff Percentage (%)</label>
              <input
                type="number"
                min={10}
                max={100}
                value={cutoff}
                onChange={(e) => setCutoff(parseFloat(e.target.value) || 60.0)}
                className="w-full bg-slate-950 border border-slate-800 rounded-xl p-3 text-white focus:outline-none focus:border-emerald-500"
              />
            </div>
          </div>

          {/* Question List Builder */}
          <div className="space-y-4 pt-4 border-t border-slate-800">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-bold text-slate-300">Question Bank ({questions.length} Questions)</h4>
              <button
                type="button"
                onClick={handleAddQuestion}
                className="px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-bold text-white transition-all cursor-pointer"
              >
                ➕ Add Question
              </button>
            </div>

            {questions.map((q, qIndex) => (
              <div key={qIndex} className="bg-slate-950 border border-slate-800 p-5 rounded-2xl space-y-4">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-emerald-400">Question #{qIndex + 1}</span>
                  <button
                    type="button"
                    onClick={() => handleRemoveQuestion(qIndex)}
                    className="text-xs text-red-400 hover:text-red-300 font-bold"
                  >
                    🗑️ Remove
                  </button>
                </div>

                <input
                  type="text"
                  required
                  value={q.question_text}
                  onChange={(e) => handleQuestionTextChange(qIndex, e.target.value)}
                  placeholder="Enter question text..."
                  className="w-full bg-slate-900 border border-slate-800 rounded-xl p-3 text-xs text-white focus:outline-none focus:border-emerald-500"
                />

                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs">
                  {q.options.map((opt, oIndex) => (
                    <div key={oIndex} className="flex items-center gap-2 bg-slate-900 p-2 rounded-xl border border-slate-800">
                      <input
                        type="radio"
                        name={`correct_q_${qIndex}`}
                        checked={opt.is_correct}
                        onChange={() => handleOptionCorrectChange(qIndex, oIndex)}
                        className="accent-emerald-500 cursor-pointer"
                      />
                      <input
                        type="text"
                        required
                        value={opt.option_text}
                        onChange={(e) => handleOptionTextChange(qIndex, oIndex, e.target.value)}
                        placeholder={`Option ${oIndex + 1}...`}
                        className="w-full bg-transparent text-white focus:outline-none"
                      />
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <div className="flex items-center justify-end gap-2 pt-4 border-t border-slate-800">
            <button
              type="button"
              onClick={() => setCreating(false)}
              className="px-5 py-2.5 rounded-xl bg-slate-800 text-slate-300 text-xs font-bold hover:bg-slate-700 transition-all cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-6 py-2.5 rounded-xl bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
            >
              Publish Assessment 🚀
            </button>
          </div>
        </form>
      )}

      {/* Active Assessments List */}
      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 animate-pulse">
          <div className="h-48 bg-slate-900/40 border border-slate-800 rounded-3xl" />
          <div className="h-48 bg-slate-900/40 border border-slate-800 rounded-3xl" />
        </div>
      ) : assessments.length === 0 ? (
        <div className="bg-slate-900/40 border border-slate-800 rounded-3xl p-12 text-center space-y-4">
          <span className="text-4xl">📝</span>
          <h3 className="text-lg font-bold text-white">No Assessments Created</h3>
          <p className="text-xs text-slate-400">Use the Gemini AI Generator or manual builder to create tests.</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {assessments.map((a: any) => (
            <div key={a.id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 space-y-4 hover:border-slate-700 transition-all flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 whitespace-nowrap shrink-0 inline-block">
                    {a.category || "Technical"}
                  </span>
                  <span className="text-xs text-slate-500 font-mono whitespace-nowrap shrink-0">⏱️ {a.time_limit} mins</span>
                </div>
                <div>
                  <h3 className="text-md font-bold text-white">{a.title}</h3>
                  <p className="text-xs text-slate-400 line-clamp-2 mt-1">{a.description || "No description provided."}</p>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800 flex items-center justify-between gap-2">
                <button
                  onClick={() => openAnalytics(a.id)}
                  className="px-3 py-2 rounded-xl bg-purple-500/10 hover:bg-purple-500/20 text-purple-300 border border-purple-500/30 text-xs font-bold transition-all cursor-pointer flex items-center gap-1"
                >
                  <span>📊 Analytics</span>
                </button>
                <button
                  onClick={() => handleDeleteAssessment(a.id, a.title)}
                  className="px-3 py-2 rounded-xl bg-red-950/40 hover:bg-red-900/60 text-red-300 border border-red-500/30 text-xs font-bold transition-all cursor-pointer"
                >
                  🗑️ Delete
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Analytics View Modal */}
      {analyticsData && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-slate-900 border border-slate-800 rounded-3xl max-w-xl w-full p-6 md:p-8 space-y-6 shadow-2xl overflow-y-auto max-h-[90vh]">
            <div className="flex items-center justify-between border-b border-slate-800 pb-4">
              <div>
                <h3 className="text-lg font-bold text-white">📊 Assessment Analytics</h3>
                <p className="text-xs text-slate-400">{analyticsData.title}</p>
              </div>
              <button onClick={() => setAnalyticsData(null)} className="text-slate-400 hover:text-white font-bold">✕</button>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-center">
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-xs text-slate-500 block">Total Attempts</span>
                <span className="text-xl font-extrabold text-white">{analyticsData.total_attempts}</span>
              </div>
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-xs text-slate-500 block">Highest Score</span>
                <span className="text-xl font-extrabold text-emerald-400">{analyticsData.highest_score}</span>
              </div>
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-xs text-slate-500 block">Average Score</span>
                <span className="text-xl font-extrabold text-purple-400">{analyticsData.average_score}</span>
              </div>
              <div className="bg-slate-950 p-3 rounded-2xl border border-slate-800">
                <span className="text-xs text-slate-500 block">Pass Rate</span>
                <span className="text-xl font-extrabold text-blue-400">{analyticsData.pass_percentage || 0}%</span>
              </div>
            </div>

            {/* Top Students Roster */}
            <div className="space-y-2">
              <h4 className="text-xs font-bold text-slate-300 uppercase tracking-wider">Top Performing Students</h4>
              {analyticsData.top_students && analyticsData.top_students.length > 0 ? (
                <div className="space-y-2 bg-slate-950 p-4 rounded-2xl border border-slate-800">
                  {analyticsData.top_students.map((st: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between text-xs py-1 border-b border-slate-900 last:border-none">
                      <span className="font-bold text-white">#{idx + 1} {st.student_name} ({st.enrollment_number})</span>
                      <span className="font-mono text-emerald-400 font-bold">{st.marks_obtained}/{st.max_marks} ({st.percentage.toFixed(1)}%)</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500">No attempts recorded yet.</p>
              )}
            </div>

            <div className="pt-4 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setAnalyticsData(null)}
                className="px-5 py-2.5 rounded-xl bg-slate-800 text-white text-xs font-bold hover:bg-slate-700 transition-all cursor-pointer"
              >
                Close Analytics
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
