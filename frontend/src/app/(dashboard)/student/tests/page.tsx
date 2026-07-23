"use client";

import React, { useState, useEffect } from "react";
import { api } from "@/services/api";
import { useAuth } from "@/context/AuthContext";

export default function TestsPage() {
  const { token } = useAuth();
  const [assessments, setAssessments] = useState<any[]>([]);
  const [scores, setScores] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Tab State: "official" | "practice"
  const [activeTab, setActiveTab] = useState<"official" | "practice">("official");

  // AI Practice Arena Generator States
  const [practiceTopic, setPracticeTopic] = useState("");
  const [practiceNumQ, setPracticeNumQ] = useState(5);
  const [generatingPractice, setGeneratingPractice] = useState(false);

  // Exam taking state
  const [activeTest, setActiveTest] = useState<any>(null);
  const [answers, setAnswers] = useState<Record<number, number>>({}); // q_id -> opt_id
  const [submittingTest, setSubmittingTest] = useState(false);
  const [scoreResult, setScoreResult] = useState<any>(null);

  const fetchData = async () => {
    try {
      setLoading(true);
      const testList = await api.getAssessmentsList();
      const scoreList = await api.getStudentScores();
      setAssessments(testList || []);
      setScores(scoreList || []);
    } catch (err: any) {
      setError(err.message || "Failed to load test parameters.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchData();
    }
  }, [token]);

  const handleGeneratePractice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!practiceTopic.trim()) return;
    setGeneratingPractice(true);
    setError(null);
    try {
      const generatedTest = await api.generatePracticeAssessment({
        topic: practiceTopic.trim(),
        num_questions: practiceNumQ
      });
      setActiveTest(generatedTest);
      setAnswers({});
      setScoreResult(null);
      setPracticeTopic("");
    } catch (err: any) {
      setError(err.message || "Failed to generate practice test.");
    } finally {
      setGeneratingPractice(false);
    }
  };

  const handleStartTest = async (testId: number) => {
    try {
      setLoading(true);
      const testDetail = await api.getAssessmentDetail(testId);
      setActiveTest(testDetail);
      setAnswers({});
      setScoreResult(null);
    } catch (err: any) {
      alert(err.message || "Failed to load test details.");
    } finally {
      setLoading(false);
    }
  };

  const handleSelectOption = (questionId: number, optionId: number) => {
    setAnswers((prev) => ({
      ...prev,
      [questionId]: optionId
    }));
  };

  const handleSubmitTest = async () => {
    if (!activeTest) return;
    setSubmittingTest(true);
    
    const formattedAnswers = Object.entries(answers).map(([qId, optId]) => ({
      question_id: parseInt(qId),
      selected_option_id: optId
    }));

    try {
      const result = await api.submitAssessmentAnswers(activeTest.id, formattedAnswers);
      setScoreResult({
        ...result,
        test_title: activeTest.title,
        cutoff: activeTest.pass_cutoff_percentage || 60.0
      });
      
      const scoreList = await api.getStudentScores();
      setScores(scoreList || []);
      setActiveTest(null);
    } catch (err: any) {
      alert(err.message || "Failed to submit answers.");
    } finally {
      setSubmittingTest(false);
    }
  };

  if (loading && !activeTest) {
    return (
      <div className="flex flex-col gap-4 animate-pulse">
        <div className="h-10 bg-slate-800 rounded w-1/3" />
        <div className="h-64 bg-slate-800 rounded" />
      </div>
    );
  }

  // Active Exam Taking View
  if (activeTest) {
    return (
      <div className="space-y-6 max-w-3xl mx-auto pb-12">
        <div className="bg-slate-900/80 border border-slate-800 rounded-3xl p-6 md:p-8 shadow-2xl flex justify-between items-center">
          <div>
            <span className="text-[10px] font-bold text-purple-400 bg-purple-500/10 px-2.5 py-1 rounded-full border border-purple-500/30 uppercase tracking-wider">
              {activeTest.is_practice ? "🎯 Self-Practice Mode" : "📋 Official Assessment"}
            </span>
            <h1 className="text-xl md:text-2xl font-extrabold text-white mt-2">{activeTest.title}</h1>
            <p className="text-slate-400 text-xs mt-1">Duration: {activeTest.time_limit} Mins | Pass Cutoff: {activeTest.pass_cutoff_percentage || 60}%</p>
          </div>
        </div>

        <div className="space-y-4">
          {activeTest.questions?.map((q: any, idx: number) => (
            <div key={q.id} className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
              <h3 className="text-sm font-bold text-slate-100 flex items-start gap-2">
                <span className="text-emerald-400 font-mono">Q{idx + 1}.</span>
                <span>{q.question_text}</span>
              </h3>
              
              <div className="space-y-2.5">
                {q.options?.map((opt: any) => (
                  <label
                    key={opt.id}
                    className={`flex items-center gap-3 p-3.5 rounded-2xl border text-xs cursor-pointer transition-all ${
                      answers[q.id] === opt.id
                        ? "bg-emerald-500/10 border-emerald-500 text-emerald-300 font-semibold shadow-lg shadow-emerald-950/30"
                        : "bg-slate-950 border-slate-800 hover:bg-slate-850 text-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name={`question_${q.id}`}
                      checked={answers[q.id] === opt.id}
                      onChange={() => handleSelectOption(q.id, opt.id)}
                      className="hidden"
                    />
                    <div className={`w-4 h-4 rounded-full border flex items-center justify-center ${
                      answers[q.id] === opt.id ? "border-emerald-400 bg-emerald-500" : "border-slate-700"
                    }`}>
                      {answers[q.id] === opt.id && <div className="w-1.5 h-1.5 rounded-full bg-slate-950" />}
                    </div>
                    <span>{opt.option_text}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="flex justify-between items-center bg-slate-900/80 border border-slate-800 rounded-3xl p-6 shadow-2xl">
          <button
            onClick={() => setActiveTest(null)}
            className="px-5 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-2xl transition-all"
          >
            Quit Test
          </button>
          <button
            onClick={handleSubmitTest}
            disabled={submittingTest}
            className="px-6 py-2.5 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold rounded-2xl shadow-lg shadow-emerald-950/40 disabled:opacity-50 transition-all cursor-pointer"
          >
            {submittingTest ? "Submitting..." : "Submit Answer Sheet 🚀"}
          </button>
        </div>
      </div>
    );
  }

  const officialTests = assessments.filter((a) => !a.is_practice);
  const practiceTests = assessments.filter((a) => a.is_practice);

  return (
    <div className="space-y-8 pb-12">
      {/* Header & Tabs */}
      <div className="bg-slate-900/60 border border-slate-800 p-6 md:p-8 rounded-3xl space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white">📝 Assessment Center</h1>
            <p className="text-slate-400 text-xs mt-1">Attempt official campus placement tests or generate custom AI self-practice assessments.</p>
          </div>
        </div>

        <div className="flex border-b border-slate-800 gap-6">
          <button
            onClick={() => setActiveTab("official")}
            className={`pb-3 text-xs font-bold tracking-wider uppercase border-b-2 transition-all cursor-pointer ${
              activeTab === "official" ? "border-emerald-500 text-emerald-400" : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            📋 Official Campus Tests ({officialTests.length})
          </button>
          <button
            onClick={() => setActiveTab("practice")}
            className={`pb-3 text-xs font-bold tracking-wider uppercase border-b-2 transition-all cursor-pointer ${
              activeTab === "practice" ? "border-purple-500 text-purple-400" : "border-transparent text-slate-400 hover:text-slate-200"
            }`}
          >
            🎯 AI Practice Arena
          </button>
        </div>
      </div>

      {/* Score Result Banner */}
      {scoreResult && (
        <div className="bg-slate-900/80 border border-slate-800 p-6 md:p-8 rounded-3xl space-y-4 shadow-2xl">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-extrabold text-white">🎉 Test Result Summary</h3>
            <button onClick={() => setScoreResult(null)} className="text-xs text-slate-400 hover:text-white">✕</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-slate-950 p-4 rounded-2xl border border-slate-800">
              <span className="text-[10px] text-slate-500 uppercase font-bold tracking-wider">Marks Scored</span>
              <p className="text-xl font-extrabold text-emerald-400 mt-1">{scoreResult.marks_obtained} / {scoreResult.max_marks}</p>
            </div>
            <div className="bg-slate-950 p-4 rounded-2xl border border-slate-800">
              <span className="text-[10px] text-slate-500 uppercase font-bold tracking-wider">Percentage</span>
              <p className="text-xl font-extrabold text-white mt-1">
                {((scoreResult.marks_obtained / scoreResult.max_marks) * 100).toFixed(1)}%
              </p>
            </div>
            <div className="bg-slate-950 p-4 rounded-2xl border border-slate-800">
              <span className="text-[10px] text-slate-500 uppercase font-bold tracking-wider">Pass Cutoff Standing</span>
              <p className={`text-sm font-extrabold mt-1 uppercase tracking-wider ${
                ((scoreResult.marks_obtained / scoreResult.max_marks) * 100) >= (scoreResult.cutoff || 60)
                  ? "text-emerald-400" : "text-red-400"
              }`}>
                {((scoreResult.marks_obtained / scoreResult.max_marks) * 100) >= (scoreResult.cutoff || 60) ? "Passed ✅" : "Cutoff Not Met ❌"}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* TAB 1: Official Campus Tests */}
      {activeTab === "official" && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          <div className="lg:col-span-2 bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Official Institute Tests</h2>
            
            <div className="space-y-3">
              {officialTests.map((test) => {
                const attempt = scores.find((sc) => sc.assessment_id === test.id);
                return (
                  <div key={test.id} className="p-5 bg-slate-950 rounded-2xl border border-slate-800/80 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="text-sm font-bold text-white">{test.title}</h3>
                        <span className="text-[10px] text-emerald-400 bg-emerald-500/10 px-2 py-0.5 rounded-full border border-emerald-500/20 font-bold">
                          Cutoff: {test.pass_cutoff_percentage || 60}%
                        </span>
                      </div>
                      <p className="text-xs text-slate-400 mt-1">{test.description || "Official placement evaluation."}</p>
                      <span className="text-[10px] text-slate-500 mt-2 block font-mono">
                        ⏱ {test.time_limit} Mins | Target: {test.target_type === "selected" ? "Selected Candidates" : "All Students"}
                      </span>
                    </div>

                    {attempt ? (
                      <div className="text-right">
                        <span className="text-xs text-emerald-400 font-bold bg-emerald-500/10 px-3 py-1.5 rounded-xl border border-emerald-500/30 block">
                          Score: {attempt.marks_obtained}/{attempt.max_marks} ({attempt.percentage.toFixed(0)}%)
                        </span>
                      </div>
                    ) : (
                      <button
                        onClick={() => handleStartTest(test.id)}
                        className="px-5 py-2.5 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white text-xs font-bold rounded-2xl shadow-lg shadow-emerald-950/40 transition-all cursor-pointer"
                      >
                        Start Exam 🚀
                      </button>
                    )}
                  </div>
                );
              })}
              {officialTests.length === 0 && (
                <p className="text-xs text-slate-500 text-center py-8">No official campus tests assigned currently.</p>
              )}
            </div>
          </div>

          {/* Attempted Scorecards Sidebar */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Exam History & Performance</h2>
            
            <div className="space-y-3 max-h-96 overflow-y-auto pr-1">
              {scores.map((sc) => (
                <div key={sc.id} className="p-4 bg-slate-950 rounded-2xl border border-slate-800 text-xs space-y-1">
                  <div className="flex justify-between items-center">
                    <strong className="text-white truncate max-w-[160px]">{sc.assessment_title}</strong>
                    <span className="text-emerald-400 font-bold font-mono">
                      {sc.marks_obtained}/{sc.max_marks}
                    </span>
                  </div>
                  <div className="flex justify-between items-center text-[10px] text-slate-400">
                    <span>Grade: {sc.percentage.toFixed(0)}%</span>
                    <span>{sc.completed_at ? sc.completed_at.split("T")[0] : ""}</span>
                  </div>
                </div>
              ))}
              {scores.length === 0 && (
                <p className="text-xs text-slate-500 text-center py-6">No test scores recorded yet.</p>
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: AI Practice Arena */}
      {activeTab === "practice" && (
        <div className="space-y-8">
          {/* Practice Generator Console */}
          <form onSubmit={handleGeneratePractice} className="bg-gradient-to-r from-purple-950/40 via-indigo-950/30 to-slate-900/60 border border-purple-500/30 rounded-3xl p-6 md:p-8 space-y-4 shadow-xl">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-bold text-purple-300 uppercase tracking-wider flex items-center gap-2">
                <span>🎯 Instant AI Practice Generator</span>
              </h2>
              <span className="text-[10px] text-purple-400 bg-purple-500/10 px-2.5 py-1 rounded-full border border-purple-500/20 font-bold">
                SELF-PRACTICE MODE
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="md:col-span-2">
                <label className="block text-slate-300 text-xs font-bold uppercase tracking-wider mb-2">
                  Topic or Skill (e.g. "Data Structures", "Quantitative Math", "React & Node.js")
                </label>
                <input
                  type="text"
                  required
                  value={practiceTopic}
                  onChange={(e) => setPracticeTopic(e.target.value)}
                  placeholder="e.g. Quantitative Aptitude & Probability"
                  className="w-full bg-slate-950 border border-purple-500/30 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-purple-400"
                />
              </div>

              <div>
                <label className="block text-slate-300 text-xs font-bold uppercase tracking-wider mb-2">
                  Questions Quantity
                </label>
                <select
                  value={practiceNumQ}
                  onChange={(e) => setPracticeNumQ(parseInt(e.target.value))}
                  className="w-full bg-slate-950 border border-purple-500/30 text-slate-100 rounded-xl px-4 py-2.5 text-xs focus:outline-none focus:border-purple-400"
                >
                  <option value={5}>5 Questions (Quick Quiz)</option>
                  <option value={10}>10 Questions (Standard Practice)</option>
                  <option value={15}>15 Questions (Full Mock Run)</option>
                </select>
              </div>
            </div>

            <button
              type="submit"
              disabled={generatingPractice}
              className="w-full py-3 bg-gradient-to-r from-purple-600 to-indigo-600 hover:from-purple-500 hover:to-indigo-500 text-white font-bold rounded-2xl text-xs tracking-wider uppercase transition-all shadow-lg shadow-purple-950/50 cursor-pointer flex items-center justify-center gap-2"
            >
              <span>{generatingPractice ? "✨ Generating Questions with Gemini..." : "⚡ Generate & Start AI Practice Run"}</span>
            </button>
          </form>

          {/* Past Practice Runs List */}
          <div className="bg-slate-900/60 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Your Past Practice Assessments ({practiceTests.length})</h2>
            
            <div className="space-y-3">
              {practiceTests.map((test) => {
                const attempt = scores.find((sc) => sc.assessment_id === test.id);
                return (
                  <div key={test.id} className="p-5 bg-slate-950 rounded-2xl border border-slate-800/80 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div>
                      <h3 className="text-sm font-bold text-purple-300">{test.title}</h3>
                      <p className="text-xs text-slate-400 mt-1">{test.description}</p>
                    </div>

                    {attempt ? (
                      <span className="text-xs text-purple-300 font-bold bg-purple-500/10 px-3 py-1.5 rounded-xl border border-purple-500/30">
                        Completed: {attempt.marks_obtained}/{attempt.max_marks} ({attempt.percentage.toFixed(0)}%)
                      </span>
                    ) : (
                      <button
                        onClick={() => handleStartTest(test.id)}
                        className="px-4 py-2 bg-purple-600 hover:bg-purple-500 text-white text-xs font-bold rounded-xl transition-all cursor-pointer"
                      >
                        Start Practice 🎯
                      </button>
                    )}
                  </div>
                );
              })}
              {practiceTests.length === 0 && (
                <p className="text-xs text-slate-500 text-center py-6">No self-practice tests generated yet. Enter a topic above to start practicing!</p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
