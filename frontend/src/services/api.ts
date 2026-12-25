import axios from "axios";

let rawBaseUrl = process.env.NEXT_PUBLIC_API_URL || "https://talentmatrix-qm1r.onrender.com/api/v1";
if (rawBaseUrl.endsWith("/")) {
  rawBaseUrl = rawBaseUrl.slice(0, -1);
}
if (!rawBaseUrl.endsWith("/api/v1")) {
  rawBaseUrl += "/api/v1";
}
rawBaseUrl += "/";
const API_BASE_URL = rawBaseUrl;

export const axiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 75000,
});

export const getImageUrl = (url: string | null | undefined): string => {
  if (!url) return "";
  if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("data:")) {
    return url;
  }
  const cleanPath = url.startsWith("/") ? url : `/${url}`;
  const hostUrl = API_BASE_URL.replace(/\/api\/v1\/?$/, "").replace(/\/+$/, "");
  return `${hostUrl}${cleanPath}`;
};

export const getFileUrl = (url: string | null | undefined): string => {
  if (!url) return "#";
  if (url.startsWith("http://") || url.startsWith("https://")) {
    return url;
  }
  const cleanPath = url.startsWith("/") ? url : `/${url}`;
  let baseApi = API_BASE_URL.replace(/\/+$/, "");
  if (!baseApi.endsWith("/api/v1")) {
    baseApi += "/api/v1";
  }
  return `${baseApi}/workflows/download-file?path=${encodeURIComponent(cleanPath)}`;
};

export const downloadFile = (fileUrl: string | null | undefined, defaultFileName?: string) => {
  if (!fileUrl) {
    alert("File URL is missing for this drive or applicant.");
    return;
  }
  const targetUrl = getFileUrl(fileUrl);
  const link = document.createElement("a");
  link.href = targetUrl;
  if (defaultFileName) {
    link.download = defaultFileName;
  }
  link.target = "_blank";
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
};

// Request Interceptor: Attach current token to headers
axiosInstance.interceptors.request.use(
  (config) => {
    const token = typeof window !== "undefined" ? localStorage.getItem("tm_token") : null;
    if (token) {
      if (config.headers && typeof config.headers.set === "function") {
        config.headers.set("Authorization", `Bearer ${token}`);
      } else {
        config.headers["Authorization"] = `Bearer ${token}`;
      }
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// Queue for pending retries during token refreshes
let isRefreshing = false;
let failedQueue: any[] = [];

const processQueue = (error: any, token: string | null = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error);
    } else {
      prom.resolve(token);
    }
  });
  failedQueue = [];
};

// Response Interceptor: Catch network errors, Render cold-starts, and 401 token refresh flows
axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    
    // Auto-retry server cold-start gateway errors (502, 503, 504) up to 2 times
    if (originalRequest && error.response && [502, 503, 504].includes(error.response.status)) {
      originalRequest._retryCount = (originalRequest._retryCount || 0) + 1;
      if (originalRequest._retryCount <= 2) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
        return axiosInstance(originalRequest);
      }
    }

    // Intercept 401 Unauthorized status errors
    if (error.response?.status === 401 && !originalRequest._retry) {
      // Do not trigger refresh or redirect if the failing request is the login API call itself
      if (originalRequest.url?.includes("auth/login")) {
        return Promise.reject(error);
      }

      if (isRefreshing) {
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject });
        })
          .then((token) => {
            originalRequest.headers["Authorization"] = "Bearer " + token;
            return axiosInstance(originalRequest);
          })
          .catch((err) => Promise.reject(err));
      }

      originalRequest._retry = true;
      isRefreshing = true;

      const refreshToken = typeof window !== "undefined" ? localStorage.getItem("tm_refresh_token") : null;
      if (!refreshToken) {
        if (typeof window !== "undefined" && window.location.pathname !== "/login") {
          localStorage.removeItem("tm_token");
          localStorage.removeItem("tm_refresh_token");
          localStorage.removeItem("tm_user");
          window.location.href = "/login";
        }
        return Promise.reject(error);
      }

      try {
        const cleanApiBase = API_BASE_URL.replace(/\/+$/, "");
        const response = await axios.post(`${cleanApiBase}/auth/refresh`, {
          refresh_token: refreshToken,
        });
        
        const { access_token, refresh_token: new_refresh_token } = response.data;
        
        if (typeof window !== "undefined") {
          localStorage.setItem("tm_token", access_token);
          localStorage.setItem("tm_refresh_token", new_refresh_token);
        }

        axiosInstance.defaults.headers.common["Authorization"] = "Bearer " + access_token;
        originalRequest.headers["Authorization"] = "Bearer " + access_token;

        processQueue(null, access_token);
        isRefreshing = false;
        return axiosInstance(originalRequest);
      } catch (refreshError) {
        processQueue(refreshError, null);
        isRefreshing = false;
        
        if (typeof window !== "undefined" && window.location.pathname !== "/login") {
          localStorage.removeItem("tm_token");
          localStorage.removeItem("tm_refresh_token");
          localStorage.removeItem("tm_user");
          window.location.href = "/login";
        }
        return Promise.reject(refreshError);
      }
    }

    // Intercept 403 Forbidden role mismatch errors: Redirect user to their valid role home page
    if (error.response?.status === 403 && typeof window !== "undefined") {
      const detailMsg = error.response.data?.detail || "";
      if (typeof detailMsg === "string" && detailMsg.includes("Permission denied. Requires role in:")) {
        const storedUser = localStorage.getItem("tm_user");
        if (storedUser) {
          try {
            const u = JSON.parse(storedUser);
            const path = window.location.pathname;
            if (u.role === "student" && !path.startsWith("/student")) {
              window.location.href = "/student";
            } else if (u.role === "recruiter" && !path.startsWith("/recruiter")) {
              window.location.href = "/recruiter";
            } else if (u.role === "institute_admin" && !path.startsWith("/institute")) {
              window.location.href = "/institute";
            } else if (u.role === "super_admin" && !path.startsWith("/admin")) {
              window.location.href = "/admin";
            }
          } catch (e) {
            // Ignore parse error
          }
        }
      }
    }
    
    // Parse error response payload cleanly
    let detail = "Unable to connect to server. Please verify backend server is active.";
    if (error.response?.data?.detail) {
      const d = error.response.data.detail;
      if (typeof d === "string") {
        detail = d;
      } else if (Array.isArray(d)) {
        detail = d.map((item: any) => item.msg || JSON.stringify(item)).join(", ");
      } else {
        detail = JSON.stringify(d);
      }
    } else if (error.response?.data?.message) {
      detail = error.response.data.message;
    } else if (error.message) {
      detail = error.message;
    }
    return Promise.reject(new Error(detail));
  }
);

export const api = {
  // Auth (Paths modified to remove leading slashes for correct baseURL resolution)
  login: async (data: { email?: string; enrollment_number?: string; password: string }) => {
    const res = await axiosInstance.post("auth/login", data);
    return res.data;
  },

  registerStudent: async (data: any) => {
    const res = await axiosInstance.post("auth/register/student", data);
    return res.data;
  },
  
  logout: async (email: string) => {
    const res = await axiosInstance.post(`auth/logout?email=${encodeURIComponent(email)}`);
    return res.data;
  },
  
  refreshToken: async (refreshToken: string) => {
    const res = await axiosInstance.post("auth/refresh", { refresh_token: refreshToken });
    return res.data;
  },

  // Student portal
  getStudentProfile: async () => {
    const res = await axiosInstance.get("students/profile");
    return res.data;
  },
  
  updateStudentProfile: async (data: any) => {
    const res = await axiosInstance.put("students/profile", data);
    return res.data;
  },
  
  getPlacementRecommendations: async () => {
    const res = await axiosInstance.get("students/recommendations");
    return res.data;
  },
  
  getStudentScores: async () => {
    const res = await axiosInstance.get("students/scores");
    return res.data;
  },

  // Resumes
  uploadResume: async (formData: FormData) => {
    const res = await axiosInstance.post("resumes/upload", formData);
    return res.data;
  },
  
  getResumeHistory: async () => {
    const res = await axiosInstance.get("resume/history");
    return res.data;
  },

  getAllInstituteResumes: async () => {
    const res = await axiosInstance.get("resumes/all");
    return res.data;
  },

  // Institute Management
  importStudentsCSV: async (formData: FormData) => {
    const res = await axiosInstance.post("institutes/students/import", formData);
    return res.data;
  },
  
  getInstituteStudents: async () => {
    const res = await axiosInstance.get("institutes/students");
    return res.data;
  },
  
  downloadStudentReport: async (format: string): Promise<Blob> => {
    const res = await axiosInstance.get(`institutes/reports/download?format=${format}`, {
      responseType: "blob",
    });
    return res.data;
  },

  createStudent: async (data: any) => {
    const res = await axiosInstance.post("institutes/students/create", data);
    return res.data;
  },

  updateInstituteStudentProfile: async (studentId: number, data: any) => {
    try {
      const res = await axiosInstance.put(`institutes/students/${studentId}`, data);
      return res.data;
    } catch (e) {
      try {
        const res = await axiosInstance.put(`institutes/student/${studentId}`, data);
        return res.data;
      } catch (err) {
        const res = await axiosInstance.put(`students/${studentId}`, data);
        return res.data;
      }
    }
  },

  // Assessments
  createAssessment: async (data: any) => {
    const res = await axiosInstance.post("assessments/create", data);
    return res.data;
  },

  // Sprint 3: AI Career Coach
  getCoachDashboard: async () => {
    const res = await axiosInstance.get("coach/dashboard");
    return res.data;
  },

  askCoachChat: async (query: string) => {
    const res = await axiosInstance.post("coach/chat", { query });
    return res.data;
  },

  // Sprint 3: Learning & Skill Roadmaps
  getRoadmaps: async () => {
    const res = await axiosInstance.get("learning/roadmaps");
    return res.data;
  },

  getRoadmapDetails: async (pathId: number) => {
    const res = await axiosInstance.get(`learning/roadmaps/${pathId}`);
    return res.data;
  },

  completeLesson: async (lessonId: number) => {
    const res = await axiosInstance.post(`learning/lessons/${lessonId}/complete`);
    return res.data;
  },

  // Sprint 3: Gamification & Leaderboard
  getGamificationProfile: async () => {
    const res = await axiosInstance.get("gamification/profile");
    return res.data;
  },

  getLeaderboard: async (limit: number = 10) => {
    const res = await axiosInstance.get(`gamification/leaderboard?limit=${limit}`);
    return res.data;
  },

  // Sprint 3: Multi-Tenant Skill Analytics
  getInstituteSkillsAnalytics: async () => {
    const res = await axiosInstance.get("analytics/institute/skills");
    return res.data;
  },

  getAdminLearningAnalytics: async () => {
    const res = await axiosInstance.get("analytics/admin/learning");
    return res.data;
  },
  
  generateAssessmentFromResume: async (data?: { custom_prompt?: string; student_id?: number; resume_id?: number; num_questions?: number }) => {
    const res = await axiosInstance.post("assessments/generate-from-resume", data || {});
    return res.data;
  },
  
  getAssessmentsList: async () => {
    const res = await axiosInstance.get("assessments/list");
    return res.data;
  },
  
  getAssessmentDetail: async (id: number) => {
    const res = await axiosInstance.get(`assessments/detail/${id}`);
    return res.data;
  },
  
  deleteAssessment: async (id: number) => {
    const res = await axiosInstance.delete(`assessments/${id}`);
    return res.data;
  },
  
  submitAssessmentAnswers: async (id: number, answersOrPayload: any) => {
    const payload = Array.isArray(answersOrPayload) ? { answers: answersOrPayload } : answersOrPayload;
    const res = await axiosInstance.post(`assessments/submit/${id}`, payload);
    return res.data;
  },

  // Analytics
  getInstituteAnalytics: async () => {
    const res = await axiosInstance.get("analytics/institute");
    return res.data;
  },
  
  getPlatformAnalytics: async () => {
    const res = await axiosInstance.get("analytics/platform");
    return res.data;
  },

  // Super Admin
  createInstitute: async (data: any) => {
    const res = await axiosInstance.post("admin/institutes", data);
    return res.data;
  },
  
  getAllInstitutes: async () => {
    const res = await axiosInstance.get("admin/institutes");
    return res.data;
  },
  
  getSystemLogs: async () => {
    const res = await axiosInstance.get("admin/logs");
    return res.data;
  },

  // Notifications
  getUserNotifications: async () => {
    const res = await axiosInstance.get("notifications");
    return res.data;
  },
  
  markNotificationAsRead: async (id: number) => {
    const res = await axiosInstance.post(`notifications/read/${id}`);
    return res.data;
  },

  // Profile Management
  getProfile: async () => {
    const res = await axiosInstance.get("profile");
    return res.data;
  },

  updateProfile: async (data: any) => {
    const res = await axiosInstance.put("profile", data);
    return res.data;
  },

  uploadAvatar: async (formData: FormData) => {
    const res = await axiosInstance.patch("profile/avatar", formData);
    return res.data;
  },

  uploadInstituteLogo: async (file: File, instituteId?: number) => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("image_type", "logo");
    if (instituteId) formData.append("institute_id", instituteId.toString());
    const res = await axiosInstance.patch("profile/avatar", formData);
    return res.data;
  },

  changePassword: async (data: { current_password: string; new_password: string }) => {
    const res = await axiosInstance.patch("profile/password", data);
    return res.data;
  },

  deleteAccount: async (confirmationPassword: string) => {
    const res = await axiosInstance.delete("profile", {
      data: { confirmation_password: confirmationPassword }
    });
    return res.data;
  },

  getActivityTimeline: async () => {
    const res = await axiosInstance.get("profile/activity");
    return res.data;
  },

  getSecurityOverview: async () => {
    const res = await axiosInstance.get("profile/security");
    return res.data;
  },

  updateNotifications: async (data: any) => {
    const res = await axiosInstance.patch("profile/notifications", data);
    return res.data;
  },

  // Interconnected Workflows
  getPendingStudentProfiles: async () => {
    const res = await axiosInstance.get("workflows/students/pending");
    return res.data;
  },

  approveStudentProfile: async (studentId: number) => {
    const res = await axiosInstance.post(`workflows/students/${studentId}/approve`);
    return res.data;
  },

  rejectStudentProfile: async (studentId: number, reason: string) => {
    const res = await axiosInstance.post(`workflows/students/${studentId}/reject`, { reason });
    return res.data;
  },

  getPendingResumes: async () => {
    const res = await axiosInstance.get("workflows/resumes/pending");
    return res.data;
  },

  reviewResume: async (resumeId: number, status: string, feedbackComments?: string) => {
    const res = await axiosInstance.post(`workflows/resumes/${resumeId}/review`, {
      status,
      feedback_comments: feedbackComments
    });
    return res.data;
  },

  createPlacementDrive: async (data: any) => {
    const res = await axiosInstance.post("workflows/placement-drives/create", data);
    return res.data;
  },

  updatePlacementDrive: async (driveId: number, data: any) => {
    const res = await axiosInstance.put(`workflows/placement-drives/${driveId}`, data);
    return res.data;
  },

  deletePlacementDrive: async (driveId: number) => {
    const res = await axiosInstance.delete(`workflows/placement-drives/${driveId}`);
    return res.data;
  },

  uploadDriveJD: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await axiosInstance.post("workflows/placement-drives/upload-jd", formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  },

  getPlacementDrives: async () => {
    const res = await axiosInstance.get("workflows/placement-drives");
    return res.data;
  },

  generatePracticeAssessment: async (data: { topic: string; num_questions?: number }) => {
    const res = await axiosInstance.post("assessments/practice/generate", data);
    return res.data;
  },

  applyPlacementDrive: async (driveId: number, data?: { resume_id?: number }) => {
    const res = await axiosInstance.post(`workflows/placement-drives/${driveId}/apply`, data || {});
    return res.data;
  },

  getDriveApplicants: async (driveId: number) => {
    const res = await axiosInstance.get(`workflows/placement-drives/${driveId}/applicants`);
    return res.data;
  },

  updateApplicationStatus: async (appId: number, data: { status: string; interview_date?: string; offer_letter_url?: string; notes?: string }) => {
    const res = await axiosInstance.patch(`workflows/placement-applications/${appId}/status`, data);
    return res.data;
  },

  getStudentApplications: async () => {
    const res = await axiosInstance.get("workflows/placement-applications/student");
    return res.data;
  },

  getVerificationScore: async (studentId: number) => {
    const res = await axiosInstance.get(`workflows/students/${studentId}/verification-score`);
    return res.data;
  },

  // Sprint 1 Resume Lifecycle & Verification APIs
  uploadResumeFile: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await axiosInstance.post("resume/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  },

  getActiveResume: async () => {
    const res = await axiosInstance.get("resume/active");
    return res.data;
  },

  deleteResumeVersion: async (versionId: number) => {
    const res = await axiosInstance.delete(`resume/version/${versionId}`);
    return res.data;
  },

  submitResumeReviewDetails: async (data: {
    resume_id: number;
    status: string;
    review_rating?: number;
    feedback_comments?: string;
    checklist?: Record<string, boolean>;
  }) => {
    const res = await axiosInstance.post("resume/review", data);
    return res.data;
  },

  getVerificationDetails: async () => {
    const res = await axiosInstance.get("verification");
    return res.data;
  },

  getVerificationHistoryTimeline: async () => {
    const res = await axiosInstance.get("verification/history");
    return res.data;
  },

  recalculateVerificationScore: async () => {
    const res = await axiosInstance.post("verification/recalculate");
    return res.data;
  },

  // Sprint 2 Assessment & Placement Extensions
  getStudentAssessmentResults: async () => {
    const res = await axiosInstance.get("assessments/results/student");
    return res.data;
  },

  getAssessmentAnalytics: async (assessmentId: number) => {
    const res = await axiosInstance.get(`assessments/analytics/institute/${assessmentId}`);
    return res.data;
  },

  scheduleInterview: async (data: any) => {
    const res = await axiosInstance.post("workflows/interviews/schedule", data);
    return res.data;
  },

  uploadOfferLetter: async (appId: number, file: File, salaryOffered?: number, joiningDate?: string) => {
    const formData = new FormData();
    formData.append("file", file);
    let url = `workflows/placement-applications/${appId}/upload-offer`;
    const params = new URLSearchParams();
    if (salaryOffered) params.append("salary_offered", salaryOffered.toString());
    if (joiningDate) params.append("joining_date", joiningDate);
    if (params.toString()) url += `?${params.toString()}`;

    const res = await axiosInstance.post(url, formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  },

  acceptOffer: async (appId: number) => {
    const res = await axiosInstance.put(`workflows/placement-applications/${appId}/accept-offer`);
    return res.data;
  },

  declineOffer: async (appId: number) => {
    const res = await axiosInstance.put(`workflows/placement-applications/${appId}/decline-offer`);
    return res.data;
  },

  // ==========================================
  // Sprint 4: Enterprise Recruiter Portal
  // ==========================================

  // Recruiter Registration
  registerRecruiter: async (data: any) => {
    const res = await axiosInstance.post("auth/register/recruiter", data);
    return res.data;
  },

  // Recruiter Dashboard
  getRecruiterDashboard: async () => {
    const res = await axiosInstance.get("companies/dashboard");
    return res.data;
  },

  // Company Profile
  getCompanyProfile: async () => {
    const res = await axiosInstance.get("companies/profile");
    return res.data;
  },

  updateCompanyProfile: async (data: any) => {
    const res = await axiosInstance.put("companies/profile", data);
    return res.data;
  },

  // Job Post CRUD
  createJobPost: async (data: any) => {
    const res = await axiosInstance.post("companies/jobs", data);
    return res.data;
  },

  getCompanyJobs: async () => {
    const res = await axiosInstance.get("companies/jobs");
    return res.data;
  },

  getJobPostDetail: async (jobId: number) => {
    const res = await axiosInstance.get(`companies/jobs/${jobId}`);
    return res.data;
  },

  updateJobPost: async (jobId: number, data: any) => {
    const res = await axiosInstance.put(`companies/jobs/${jobId}`, data);
    return res.data;
  },

  deleteJobPost: async (jobId: number) => {
    const res = await axiosInstance.delete(`companies/jobs/${jobId}`);
    return res.data;
  },

  // Applicant Management
  getJobApplicants: async (jobId: number) => {
    const res = await axiosInstance.get(`companies/jobs/${jobId}/applicants`);
    return res.data;
  },

  triggerAIRanking: async (jobId: number) => {
    const res = await axiosInstance.post(`companies/jobs/${jobId}/ai-rank`);
    return res.data;
  },

  updateApplicationStage: async (applicationId: number, data: { stage: string; feedback?: string; score?: number; scheduled_at?: string; rejection_reason?: string }) => {
    const res = await axiosInstance.patch(`companies/applications/${applicationId}/stage`, data);
    return res.data;
  },

  // Recruitment Analytics
  getRecruitmentAnalytics: async () => {
    const res = await axiosInstance.get("companies/analytics");
    return res.data;
  },

  // Student Job Browsing
  getPublicJobs: async (filters?: { role_type?: string; location?: string }) => {
    let url = "companies/public/jobs";
    const params = new URLSearchParams();
    if (filters?.role_type) params.append("role_type", filters.role_type);
    if (filters?.location) params.append("location", filters.location);
    if (params.toString()) url += `?${params.toString()}`;
    const res = await axiosInstance.get(url);
    return res.data;
  },

  applyToJob: async (jobId: number, data?: { cover_letter?: string; resume_id?: number }) => {
    const res = await axiosInstance.post(`companies/public/jobs/${jobId}/apply`, {
      job_post_id: jobId,
      ...(data || {})
    });
    return res.data;
  },

  getMyJobApplications: async () => {
    const res = await axiosInstance.get("companies/public/my-applications");
    return res.data;
  },

  // Company Registration Codes (Super Admin)
  generateCompanyCode: async (data?: { target_company?: string }) => {
    const res = await axiosInstance.post("admin/company-codes/generate", data || {});
    return res.data;
  },

  getCompanyCodes: async () => {
    const res = await axiosInstance.get("admin/company-codes");
    return res.data;
  },

  approveCompanyCode: async (codeId: number) => {
    const res = await axiosInstance.post(`admin/company-codes/${codeId}/approve`);
    return res.data;
  },

  rejectCompanyCode: async (codeId: number, reason?: string) => {
    const res = await axiosInstance.post(`admin/company-codes/${codeId}/reject`, { reason });
    return res.data;
  },

  cleanupDuplicates: async () => {
    const res = await axiosInstance.post("admin/cleanup-duplicates");
    return res.data;
  },

  searchGlobalStudents: async (query?: string, instituteId?: number) => {
    let url = "admin/students/search";
    const params = new URLSearchParams();
    if (query) params.append("q", query);
    if (instituteId) params.append("institute_id", instituteId.toString());
    if (params.toString()) url += `?${params.toString()}`;
    const res = await axiosInstance.get(url);
    return res.data;
  },

  updateInstitute: async (instituteId: number, data: any) => {
    const res = await axiosInstance.put(`admin/institutes/${instituteId}`, data);
    return res.data;
  },

  // ==========================================
  // Modules 19-33 Enterprise API Extensions
  // ==========================================
  getCompanyAIDashboard: async () => {
    const res = await axiosInstance.get("companies/ai-dashboard");
    return res.data;
  },

  askAIRecruiterAssistant: async (query: string, jobPostId?: number) => {
    const res = await axiosInstance.post("companies/ai-assistant/chat", { query, job_post_id: jobPostId });
    return res.data;
  },

  compareCandidates: async (studentIds: number[], jobPostId?: number) => {
    const res = await axiosInstance.post("companies/candidates/compare", { student_ids: studentIds, job_post_id: jobPostId });
    return res.data;
  },

  getCompanyDocuments: async () => {
    const res = await axiosInstance.get("companies/documents");
    return res.data;
  },

  uploadCompanyDocument: async (data: any) => {
    const res = await axiosInstance.post("companies/documents", data);
    return res.data;
  },

  getCompanyTalentPools: async () => {
    const res = await axiosInstance.get("companies/talent-pools");
    return res.data;
  },

  createTalentPool: async (data: any) => {
    const res = await axiosInstance.post("companies/talent-pools", data);
    return res.data;
  },

  submitInterviewFeedback: async (data: any) => {
    const res = await axiosInstance.post("companies/interviews/feedback", data);
    return res.data;
  },

  getRecruitmentEvents: async () => {
    const res = await axiosInstance.get("companies/calendar/events");
    return res.data;
  },

  createRecruitmentEvent: async (data: any) => {
    const res = await axiosInstance.post("companies/calendar/events", data);
    return res.data;
  },

  getChatConversations: async () => {
    const res = await axiosInstance.get("chat/conversations");
    return res.data;
  },

  getChatMessages: async (partnerUserId: number) => {
    const res = await axiosInstance.get(`chat/messages/${partnerUserId}`);
    return res.data;
  },

  sendChatMessage: async (data: { receiver_user_id: number; message_text: string; attachment_url?: string; attachment_type?: string }) => {
    const res = await axiosInstance.post("chat/send", data);
    return res.data;
  },

  issueDigitalOffer: async (data: any) => {
    const res = await axiosInstance.post("offers/issue", data);
    return res.data;
  },

  getStudentOffers: async () => {
    const res = await axiosInstance.get("offers/student");
    return res.data;
  },

  respondToOffer: async (offerId: number, action: "accept" | "reject", rejectionReason?: string) => {
    const res = await axiosInstance.put(`offers/${offerId}/respond`, { action, rejection_reason: rejectionReason });
    return res.data;
  },

  getFraudRiskLogs: async () => {
    const res = await axiosInstance.get("admin/fraud-detection/logs");
    return res.data;
  },

  scanStudentFraud: async (studentId: number) => {
    const res = await axiosInstance.post(`admin/fraud-detection/scan/${studentId}`);
    return res.data;
  },

  resolveFraudFlag: async (logId: number, notes?: string) => {
    const res = await axiosInstance.put(`admin/fraud-detection/resolve/${logId}`, { resolution_notes: notes });
    return res.data;
  },

  getGlobalSearchResults: async (query: string) => {
    const res = await axiosInstance.get(`search/global?q=${encodeURIComponent(query)}`);
    return res.data;
  },

  uploadCompanyLogo: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await axiosInstance.post("companies/profile/logo", formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  },

  getCompanyTeam: async () => {
    const res = await axiosInstance.get("companies/team");
    return res.data;
  },

  addCompanyTeamMember: async (data: { full_name: string; email: string; password: string; company_role: string; designation?: string; department?: string }) => {
    const res = await axiosInstance.post("companies/team", data);
    return res.data;
  },

  updateCompanyTeamMember: async (memberId: number, data: { company_role?: string; designation?: string; department?: string; is_active?: boolean }) => {
    const res = await axiosInstance.patch(`companies/team/${memberId}`, data);
    return res.data;
  },

  deactivateCompanyTeamMember: async (memberId: number) => {
    const res = await axiosInstance.delete(`companies/team/${memberId}`);
    return res.data;
  },

  uploadCompanyDocumentMultipart: async (file: File, title: string, documentType: string, version: string = "v1.0") => {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", title);
    formData.append("document_type", documentType);
    formData.append("version", version);
    const res = await axiosInstance.post("companies/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" }
    });
    return res.data;
  },

  getAdminCompanies: async (verificationStatus?: string) => {
    const url = verificationStatus ? `admin/companies?verification_status=${encodeURIComponent(verificationStatus)}` : "admin/companies";
    const res = await axiosInstance.get(url);
    return res.data;
  },

  updateAdminCompanyVerification: async (companyId: number, verificationStatus: string, verificationNotes?: string) => {
    const res = await axiosInstance.patch(`admin/companies/${companyId}/verification`, {
      verification_status: verificationStatus,
      verification_notes: verificationNotes,
    });
    return res.data;
  },

  getSystemAuditLogs: async (action?: string, userRole?: string) => {
    let url = "admin/audit-logs/system";
    const params = new URLSearchParams();
    if (action) params.append("action", action);
    if (userRole) params.append("user_role", userRole);
    if (params.toString()) url += `?${params.toString()}`;
    const res = await axiosInstance.get(url);
    return res.data;
  },
};

