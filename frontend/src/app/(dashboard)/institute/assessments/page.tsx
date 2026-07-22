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

  // Gemini AI Prompting & Selection States
  const [customPrompt, setCustomPrompt] = useState("");
  const [selectedStudentForAI, setSelectedStudentForAI] = useState<string>("");

  // Creation States
  const [creating, setCreating] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [timeLimit, setTimeLimit] = useState(30);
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
        student_id: studentIdNum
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

  const handleToggleTargetStudent = (sId: number) => {
    setTargetStudentIds((prev) =>
      prev.includes(sId) ? prev.filter((id) => id !== sId) : [...prev, sId]
    );
  };

  const handleAddQuestion = () => {
    setQuestions((prev) => [
      ...prev,
      {
        question_text: "",
        points: 5,
        options: [
          { option_text: "", is_correct: false },
          { option_text: "", is_correct: false }
        ]
      }
    ]);
  };

  const handleRemoveQuestion = (qIdx: number) => {
    setQuestions((prev) => prev.filter((_, idx) => idx !== qIdx));
  };

  const handleQuestionTextChange = (qIdx: number, val: string) => {
    setQuestions((prev) => {
      const updated = [...prev];
      updated[qIdx].question_text = val;
      return updated;
    });
  };

  const handleAddOption = (qIdx: number) => {
    setQuestions((prev) => {
      const updated = [...prev];
      updated[qIdx].options.push({ option_text: "", is_correct: false });
      return updated;
    });
  };

  const handleOptionTextChange = (qIdx: number, oIdx: number, val: string) => {
    setQuestions((prev) => {
      const updated = [...prev];
      updated[qIdx].options[oIdx].option_text = val;
      return updated;
    });
  };

  const handleToggleOptionCorrect = (qIdx: number, oIdx: number) => {
    setQuestions((prev) => {
      const updated = [...prev];
      updated[qIdx].options.forEach((opt, idx) => {
        opt.is_correct = idx === oIdx;
      });
      return updated;
    });
  };

  const handleCreateAssessment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (questions.length === 0) {
      alert("Must add at least 1 question before saving.");
      return;
    }
    if (targetType === "selected" && targetStudentIds.length === 0) {
      alert("Please select at least one student candidate when targeting Particular Students.");
      return;
    }

    try {
      const payload = {
        title,
        description,
        time_limit: timeLimit,
        target_type: targetType,
        target_student_ids: targetType === "selected" ? targetStudentIds : [],
        questions
      };
      await api.createAssessment(payload);
      setMessage({ type: "success", text: `Assessment '${title}' published successfully!` });

      setTitle("");
      setDescription("");
      setTimeLimit(30);
      setQuestions([]);
      setTargetType("all");
      setTargetStudentIds([]);
      setCreating(false);

      fetchAssessmentsAndStudents();
    } catch (err: any) {
      alert(err.message || "Failed to create assessment.");
    }
  };

  if (loading && assessments.length === 0) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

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

      {/* AI Generating Modal / Loading Overlay */}
      {generatingAI && (
        <div className="fixed inset-0 bg-slate-950/80 backdrop-blur-md z-50 flex flex-col items-center justify-center space-y-4">
          <div className="w-16 h-16 border-4 border-purple-500 border-t-transparent rounded-full animate-spin" />
          <h3 className="text-lg font-bold text-white tracking-wide">✨ Gemini AI Constructing Assessment...</h3>
          <p className="text-xs text-slate-400 max-w-sm text-center">Synthesizing topic prompt instructions, parsing technical skills, and building customized MCQ question sheets...</p>
        </div>
      )}

      {/* Page Header */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl">
        <div>
          <h1 className="text-2xl md:text-3xl font-extrabold text-white tracking-tight">📝 Placement & Skill Assessments</h1>
          <p className="text-xs text-slate-400 mt-1">Prompt Gemini AI to build custom tests (e.g. Aptitude/Tech) or generate resume-tailored tests for all or selected students.</p>
        </div>
        
        <div className="flex flex-wrap gap-3">
          {!creating ? (
            <button
              onClick={() => setCreating(true)}
              className="px-5 py-2.5 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold rounded-2xl shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
            >
              ➕ New Assessment
            </button>
          ) : (
            <button
              onClick={() => setCreating(false)}
              className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-2xl transition-all cursor-pointer"
            >
              View Active List
            </button>
          )}
        </div>
      </div>

      {/* Gemini AI Generator Console (Visible when setting up) */}
      {creating && (
        <div className="bg-gradient-to-r from-purple-950/40 via-indigo-950/30 to-slate-900/60 border border-purple-500/30 rounded-3xl p-6 md:p-8 space-y-4 shadow-xl">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-purple-300 uppercase tracking-wider flex items-center gap-2">
              <span>✨ Gemini AI Test Generator Console</span>
            </h2>
            <span className="text-[10px] text-purple-400 bg-purple-500/10 px-2.5 py-1 rounded-full border border-purple-500/20 font-bold">
              PROMPT ASSISTED
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-slate-300 text-xs font-bold uppercase tracking-wider mb-2">
                1. Custom Topic Prompt (e.g., "Aptitude & Math Test" or "React & Node.js")
              </label>
              <input
                type="text"
                value={customPrompt}
                onChange={(e) => setCustomPrompt(e.target.value)}
                placeholder="e.g., Create an Aptitude, Logical Reasoning & Quantitative Math test"
                className="w-full bg-slate-950 border border-purple-500/30 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-purple-400"
              />
            </div>

            <div>
              <label className="block text-slate-300 text-xs font-bold uppercase tracking-wider mb-2">
                2. Student Resume Focus (Optional Candidate Context)
              </label>
              <select
                value={selectedStudentForAI}
                onChange={(e) => setSelectedStudentForAI(e.target.value)}
                className="w-full bg-slate-950 border border-purple-500/30 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-purple-400"
              >
                <option value="">🌐 General Campus Test (No Specific Resume)</option>
                {students.map((s) => (
                  <option key={s.id} value={s.id}>
                    👤 {s.full_name} ({s.enrollment_number || `ID ${s.id}`}) - {s.department || "Student"}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <button
            type="button"
            onClick={handleGenerateAIAssessment}
            disabled={generatingAI}
            className="w-full py-3 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold rounded-2xl text-xs tracking-wider uppercase transition-all shadow-lg shadow-purple-950/50 cursor-pointer flex items-center justify-center gap-2"
          >
            <span>🚀 Generate Test Questions with Gemini AI</span>
          </button>
        </div>
      )}

      {!creating ? (
        /* List Assessments */
        <div className="bg-slate-900/60 border border-slate-800 rounded-3xl overflow-hidden shadow-2xl">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-950 text-slate-400 uppercase font-bold tracking-wider border-b border-slate-800">
                  <th className="py-4 px-6">Test Title</th>
                  <th className="py-4 px-6">Description</th>
                  <th className="py-4 px-6">Time Limit</th>
                  <th className="py-4 px-6">Audience Target</th>
                  <th className="py-4 px-6">Status</th>
                  <th className="py-4 px-6 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {assessments.map((as) => (
                  <tr key={as.id} className="hover:bg-slate-800/30 text-slate-300 font-medium transition-all">
                    <td className="py-4 px-6 text-white font-bold">{as.title}</td>
                    <td className="py-4 px-6 text-slate-400 truncate max-w-xs">{as.description || "N/A"}</td>
                    <td className="py-4 px-6 font-mono text-slate-300">{as.time_limit} Mins</td>
                    <td className="py-4 px-6">
                      {as.target_type === "selected" ? (
                        <span className="bg-purple-500/10 text-purple-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-purple-500/30">
                          👤 Selected Students ({as.target_student_ids?.length || 0})
                        </span>
                      ) : (
                        <span className="bg-blue-500/10 text-blue-300 text-[10px] font-bold px-2.5 py-1 rounded-full border border-blue-500/30">
                          🌐 All Campus Students
                        </span>
                      )}
                    </td>
                    <td className="py-4 px-6">
                      <span className="bg-emerald-500/10 text-emerald-400 text-[10px] uppercase font-bold px-2.5 py-1 rounded-full border border-emerald-500/30">
                        Published
                      </span>
                    </td>
                    <td className="py-4 px-6 text-right">
                      <button
                        onClick={() => handleDeleteAssessment(as.id, as.title)}
                        className="px-3.5 py-1.5 rounded-xl bg-red-950/40 hover:bg-red-900/60 border border-red-500/40 text-red-300 text-xs font-bold transition-all cursor-pointer flex items-center gap-1 ml-auto"
                      >
                        <span>🗑️ Delete</span>
                      </button>
                    </td>
                  </tr>
                ))}
                {assessments.length === 0 && (
                  <tr>
                    <td colSpan={6} className="text-center py-12 text-slate-500">
                      No assessments registered. Click '➕ New Assessment' to configure.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        /* Create Assessment Form */
        <form onSubmit={handleCreateAssessment} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 md:p-8 shadow-2xl space-y-6">
          <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-3">Test Configuration & Targeting</h2>

          {/* Audience Targeting Selector */}
          <div className="p-5 bg-slate-950 border border-slate-800 rounded-2xl space-y-3">
            <label className="block text-slate-300 text-xs font-bold uppercase tracking-wider">🎯 Select Target Audience</label>
            <div className="flex flex-wrap gap-6">
              <label className="flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
                <input
                  type="radio"
                  name="targetType"
                  value="all"
                  checked={targetType === "all"}
                  onChange={() => setTargetType("all")}
                  className="accent-emerald-500 w-4 h-4"
                />
                <span>🌐 All Campus Students</span>
              </label>

              <label className="flex items-center gap-2 text-xs text-slate-200 cursor-pointer">
                <input
                  type="radio"
                  name="targetType"
                  value="selected"
                  checked={targetType === "selected"}
                  onChange={() => setTargetType("selected")}
                  className="accent-purple-500 w-4 h-4"
                />
                <span>👤 Particular Selected Candidates</span>
              </label>
            </div>

            {targetType === "selected" && (
              <div className="mt-3 p-4 bg-slate-900 border border-slate-800 rounded-xl space-y-2 max-h-48 overflow-y-auto">
                <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider block mb-1">Select Candidates to Assign:</span>
                {students.map((s) => (
                  <label key={s.id} className="flex items-center gap-3 text-xs text-slate-300 hover:text-white cursor-pointer py-1">
                    <input
                      type="checkbox"
                      checked={targetStudentIds.includes(s.id)}
                      onChange={() => handleToggleTargetStudent(s.id)}
                      className="accent-purple-500 w-4 h-4"
                    />
                    <span>{s.full_name} ({s.enrollment_number || `ID ${s.id}`}) - {s.department || "Student"}</span>
                  </label>
                ))}
                {students.length === 0 && (
                  <p className="text-xs text-slate-500">No active student profiles found.</p>
                )}
              </div>
            )}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="md:col-span-2">
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Test Title</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Data Structures Practice Run"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Time Limit (Mins)</label>
              <input
                type="number"
                required
                value={timeLimit}
                onChange={(e) => setTimeLimit(parseInt(e.target.value))}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div className="md:col-span-3">
              <label className="block text-slate-400 text-xs font-bold uppercase tracking-wider mb-2">Description</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Provide test context or placement eligibility rules..."
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-xl p-4 text-xs focus:outline-none focus:border-emerald-500 h-20 resize-none"
              />
            </div>
          </div>

          {/* Dynamic Question Builder */}
          <div className="space-y-6 border-t border-slate-800 pt-6">
            <div className="flex justify-between items-center">
              <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Questions Panel ({questions.length} Items)</h3>
              <button
                type="button"
                onClick={handleAddQuestion}
                className="px-3.5 py-1.5 bg-slate-950 hover:bg-slate-800 border border-slate-800 text-slate-300 text-xs font-semibold rounded-xl"
              >
                ➕ Add Question Item
              </button>
            </div>

            <div className="space-y-4">
              {questions.map((q, qIdx) => (
                <div key={qIdx} className="p-5 bg-slate-950 border border-slate-800 rounded-2xl space-y-4 relative">
                  <button
                    type="button"
                    onClick={() => handleRemoveQuestion(qIdx)}
                    className="absolute top-4 right-4 text-xs font-bold text-red-400 hover:underline"
                  >
                    Delete Question ✕
                  </button>

                  <div className="max-w-2xl">
                    <label className="block text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-2">Question {qIdx + 1}</label>
                    <input
                      type="text"
                      required
                      value={q.question_text}
                      onChange={(e) => handleQuestionTextChange(qIdx, e.target.value)}
                      placeholder="Input MCQ Question Text..."
                      className="w-full bg-slate-900 border border-slate-800 text-slate-100 rounded-xl px-4 py-2 text-xs focus:outline-none"
                    />
                  </div>

                  {/* Options */}
                  <div className="space-y-2 pl-4 border-l border-slate-800">
                    <div className="flex justify-between items-center max-w-md">
                      <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Option Choices</span>
                      <button
                        type="button"
                        onClick={() => handleAddOption(qIdx)}
                        className="text-[10px] font-bold text-emerald-400 hover:underline"
                      >
                        + Add Choice
                      </button>
                    </div>

                    {q.options.map((opt, oIdx) => (
                      <div key={oIdx} className="flex items-center gap-3 max-w-md">
                        <input
                          type="checkbox"
                          checked={opt.is_correct}
                          onChange={() => handleToggleOptionCorrect(qIdx, oIdx)}
                          className="w-4 h-4 accent-emerald-500"
                        />
                        <input
                          type="text"
                          required
                          value={opt.option_text}
                          onChange={(e) => handleOptionTextChange(qIdx, oIdx, e.target.value)}
                          placeholder={`Option ${oIdx + 1}`}
                          className="flex-1 bg-slate-900 border border-slate-800 text-slate-100 rounded-xl px-3 py-1.5 text-xs focus:outline-none"
                        />
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </div>

          <button
            type="submit"
            className="w-full py-3.5 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white font-bold rounded-2xl text-xs tracking-wider uppercase transition-all shadow-lg shadow-emerald-950/40 cursor-pointer"
          >
            Save & Publish Assessment 🚀
          </button>
        </form>
      )}
    </div>
  );
}
