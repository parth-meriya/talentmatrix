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
      setAssessments(testList);
      setScores(scoreList);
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
    
    // Format payload
    const formattedAnswers = Object.entries(answers).map(([qId, optId]) => ({
      question_id: parseInt(qId),
      selected_option_id: optId
    }));

    try {
      const result = await api.submitAssessmentAnswers(activeTest.id, formattedAnswers);
      setScoreResult(result);
      
      // Refresh rosters
      const scoreList = await api.getStudentScores();
      setScores(scoreList);
      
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

  // Exam view interface
  if (activeTest) {
    return (
      <div className="space-y-6 max-w-3xl mx-auto">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <h1 className="text-2xl font-bold text-white">{activeTest.title}</h1>
          <p className="text-slate-400 text-xs mt-1">Duration Limit: {activeTest.time_limit} Minutes</p>
        </div>

        <div className="space-y-4">
          {activeTest.questions?.map((q: any, idx: number) => (
            <div key={q.id} className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-4">
              <h3 className="text-sm font-bold text-slate-200">
                Q{idx + 1}. {q.question_text}
              </h3>
              
              <div className="space-y-2">
                {q.options?.map((opt: any) => (
                  <label
                    key={opt.id}
                    className={`flex items-center gap-3 p-3 rounded-lg border text-xs cursor-pointer transition-all ${
                      answers[q.id] === opt.id
                        ? "bg-emerald-500/10 border-emerald-500 text-emerald-400 font-semibold"
                        : "bg-slate-950 border-slate-800 hover:bg-slate-800 text-slate-300"
                    }`}
                  >
                    <input
                      type="radio"
                      name={`question_${q.id}`}
                      checked={answers[q.id] === opt.id}
                      onChange={() => handleSelectOption(q.id, opt.id)}
                      className="hidden"
                    />
                    <span>{opt.option_text}</span>
                  </label>
                ))}
              </div>
            </div>
          ))}
        </div>

        <div className="flex justify-between items-center bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md">
          <button
            onClick={() => setActiveTest(null)}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg"
          >
            Quit Test
          </button>
          <button
            onClick={handleSubmitTest}
            disabled={submittingTest}
            className="px-6 py-2 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white text-xs font-bold rounded-lg disabled:opacity-50"
          >
            {submittingTest ? "Submitting..." : "Submit Answer Sheet"}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-bold tracking-tight text-white">Assessments Portal</h1>
        <p className="text-slate-400 text-sm mt-1">Take assigned tests to evaluate skill metrics.</p>
      </div>

      {scoreResult && (
        <div className="bg-emerald-500/10 border border-emerald-500/20 text-emerald-400 p-6 rounded-xl space-y-2">
          <h3 className="font-bold text-lg">🎉 Assessment Completed Successfully!</h3>
          <p className="text-xs text-slate-300">
            You scored <strong className="text-emerald-400">{scoreResult.marks_obtained}</strong> out of{" "}
            <strong>{scoreResult.max_marks}</strong> marks.
          </p>
          <button
            onClick={() => setScoreResult(null)}
            className="mt-2 text-xs text-emerald-400 underline"
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* Available Tests */}
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-4">
          <h2 className="text-sm font-bold text-white mb-2 uppercase tracking-wider text-slate-400">Assigned Assessments</h2>
          
          <div className="space-y-3">
            {assessments.map((test) => {
              const alreadyAttempted = scores.some((sc) => sc.assessment_id === test.id);
              return (
                <div
                  key={test.id}
                  className="p-4 bg-slate-950 rounded-xl border border-slate-800 flex justify-between items-center"
                >
                  <div>
                    <h3 className="text-sm font-bold text-slate-100">{test.title}</h3>
                    <p className="text-xs text-slate-400 mt-1">{test.description}</p>
                    <span className="text-[10px] text-slate-500 mt-2 block">
                      ⏱ {test.time_limit} mins | questions: multiple choice
                    </span>
                  </div>
                  {alreadyAttempted ? (
                    <span className="text-xs text-slate-500 font-semibold px-3 py-1 bg-slate-900 border border-slate-800 rounded-lg">
                      Attempted
                    </span>
                  ) : (
                    <button
                      onClick={() => handleStartTest(test.id)}
                      className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg transition-all"
                    >
                      Start Test
                    </button>
                  )}
                </div>
              );
            })}
            {assessments.length === 0 && (
              <p className="text-xs text-slate-500 text-center py-6">No active assessments found.</p>
            )}
          </div>
        </div>

        {/* Scores Roster */}
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-4">
          <h2 className="text-sm font-bold text-white mb-2 uppercase tracking-wider text-slate-400">Attempted Scorecards</h2>
          
          <div className="space-y-3 max-h-80 overflow-y-auto pr-2">
            {scores.map((sc) => (
              <div key={sc.id} className="p-3 bg-slate-950 rounded-lg border border-slate-800 text-xs">
                <div className="flex justify-between items-center">
                  <strong className="text-slate-200 truncate">{sc.assessment_title}</strong>
                  <span className="text-emerald-400 font-bold">
                    {sc.marks_obtained}/{sc.max_marks}
                  </span>
                </div>
                <p className="text-[10px] text-slate-500 mt-1">
                  Grade Percentage: {sc.percentage.toFixed(0)}%
                </p>
              </div>
            ))}
            {scores.length === 0 && (
              <p className="text-xs text-slate-500 text-center py-4">No attempts recorded.</p>
            )}
          </div>
        </div>

      </div>
    </div>
  );
}
