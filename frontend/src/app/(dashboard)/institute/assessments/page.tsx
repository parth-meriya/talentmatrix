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
  const [loading, setLoading] = useState(true);
  
  // Creation States
  const [creating, setCreating] = useState(false);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [timeLimit, setTimeLimit] = useState(30);
  const [questions, setQuestions] = useState<QuestionInput[]>([]);

  const fetchAssessments = async () => {
    try {
      setLoading(true);
      const data = await api.getAssessmentsList();
      setAssessments(data);
    } catch (err: any) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (token) {
      fetchAssessments();
    }
  }, [token]);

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
      // Force single-select behavior for MCQs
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

    try {
      const payload = {
        title,
        description,
        time_limit: timeLimit,
        questions
      };
      await api.createAssessment(payload);
      
      // Clean forms
      setTitle("");
      setDescription("");
      setTimeLimit(30);
      setQuestions([]);
      setCreating(false);
      
      fetchAssessments();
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
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h1 className="text-3xl font-bold tracking-tight text-white">Placement Assessments</h1>
          <p className="text-slate-400 text-sm mt-1">Design mock or placement eligibility tests, review questionnaire structures.</p>
        </div>
        {!creating ? (
          <button
            onClick={() => setCreating(true)}
            className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-lg transition-all"
          >
            ➕ New Assessment
          </button>
        ) : (
          <button
            onClick={() => setCreating(false)}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-all"
          >
            View Active List
          </button>
        )}
      </div>

      {!creating ? (
        /* List Assessments */
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="border-b border-slate-800 text-slate-500 uppercase font-bold tracking-wider">
                <th className="py-3 px-4">Test Title</th>
                <th className="py-3 px-4">Description</th>
                <th className="py-3 px-4">Time Limit</th>
                <th className="py-3 px-4">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800">
              {assessments.map((as) => (
                <tr key={as.id} className="hover:bg-slate-950/40 text-slate-300 font-medium">
                  <td className="py-3 px-4 text-white font-bold">{as.title}</td>
                  <td className="py-3 px-4 text-slate-400 truncate max-w-xs">{as.description}</td>
                  <td className="py-3 px-4 font-mono">{as.time_limit} Minutes</td>
                  <td className="py-3 px-4">
                    <span className="bg-emerald-500/10 text-emerald-400 text-[10px] uppercase font-bold px-2 py-1 rounded border border-emerald-500/20">
                      Published
                    </span>
                  </td>
                </tr>
              ))}
              {assessments.length === 0 && (
                <tr>
                  <td colSpan={4} className="text-center py-8 text-slate-500">
                    No assessments registered. Click 'New Assessment' to add.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      ) : (
        /* Create Assessment Form */
        <form onSubmit={handleCreateAssessment} className="bg-slate-900 border border-slate-800 rounded-xl p-6 shadow-md space-y-6">
          <h2 className="text-lg font-bold text-white border-b border-slate-800 pb-3">Configure Test Setup</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div className="md:col-span-2">
              <label className="block text-slate-400 text-xs font-semibold mb-2">Test Title</label>
              <input
                type="text"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Data Structures Practice Run"
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div>
              <label className="block text-slate-400 text-xs font-semibold mb-2">Time Limit (Mins)</label>
              <input
                type="number"
                required
                value={timeLimit}
                onChange={(e) => setTimeLimit(parseInt(e.target.value))}
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500"
              />
            </div>
            <div className="md:col-span-3">
              <label className="block text-slate-400 text-xs font-semibold mb-2">Description</label>
              <textarea
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Provide test context or placement eligibility rules..."
                className="w-full bg-slate-950 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-sm focus:outline-none focus:border-emerald-500 h-20 resize-none"
              />
            </div>
          </div>

          {/* Dynamic Question Builder */}
          <div className="space-y-6 border-t border-slate-800 pt-6">
            <div className="flex justify-between items-center">
              <h3 className="text-sm font-bold text-white uppercase tracking-wider text-slate-400">Questions Panel</h3>
              <button
                type="button"
                onClick={handleAddQuestion}
                className="px-3 py-1.5 bg-slate-950 hover:bg-slate-800 border border-slate-800 text-slate-300 text-xs font-semibold rounded-lg"
              >
                ➕ Add Question Item
              </button>
            </div>

            <div className="space-y-4">
              {questions.map((q, qIdx) => (
                <div key={qIdx} className="p-4 bg-slate-950 border border-slate-800 rounded-xl space-y-4 relative">
                  <button
                    type="button"
                    onClick={() => handleRemoveQuestion(qIdx)}
                    className="absolute top-4 right-4 text-xs text-rose-400 hover:underline"
                  >
                    Delete Question
                  </button>

                  <div className="max-w-2xl">
                    <label className="block text-slate-400 text-[10px] font-semibold uppercase tracking-wider mb-2">Question {qIdx + 1}</label>
                    <input
                      type="text"
                      required
                      value={q.question_text}
                      onChange={(e) => handleQuestionTextChange(qIdx, e.target.value)}
                      placeholder="Input MCQ Question Text..."
                      className="w-full bg-slate-900 border border-slate-800 text-slate-100 rounded-lg px-4 py-2 text-xs focus:outline-none"
                    />
                  </div>

                  {/* Options */}
                  <div className="space-y-2 pl-4 border-l border-slate-850">
                    <div className="flex justify-between items-center max-w-md">
                      <span className="text-[10px] text-slate-500 font-bold uppercase tracking-wider">Option Choices</span>
                      <button
                        type="button"
                        onClick={() => handleAddOption(qIdx)}
                        className="text-[10px] text-emerald-400 hover:underline"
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
                          className="flex-1 bg-slate-900 border border-slate-800 text-slate-100 rounded-lg px-3 py-1.5 text-xs focus:outline-none"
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
            className="w-full py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-400 hover:to-teal-400 text-white font-bold rounded-lg text-xs tracking-wider uppercase transition-all"
          >
            Save & Publish Assessment
          </button>
        </form>
      )}
    </div>
  );
}
