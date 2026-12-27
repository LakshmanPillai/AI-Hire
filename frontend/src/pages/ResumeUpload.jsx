import ResumePlan from "../components/resume/analysis/ResumePlan";
import {useAuth} from "../context/AuthContext";
import api from "../services/api";
import { useState } from "react";
import toast from "react-hot-toast";

import DashboardLayout from "../components/dashboard/layout/DashboardLayout";

import UploadZone from "../components/resume/upload/UploadZone";
import FileCard from "../components/resume/upload/FileCard";

import ATSScoreCard from "../components/resume/analysis/ATSScoreCard";
import SkillsCard from "../components/resume/analysis/SkillsCard";

import ResumeSummary from "../components/resume/analysis/ResumeSummary";
import MatchBreakdown from "../components/resume/analysis/MatchBreakdown";
import { useNavigate } from "react-router-dom";
import JobDescriptionCard from "../components/resume/job/JobDescriptionCard";
import AnalysisTabs from "../components/resume/tabs/AnalysisTabs";
import { tailorResume } from "../services/resume/tailorService";
import {
  uploadResume,
  analyzeATS,
  analyzeMatch,
} from "../services/resume/resumeService";

function ResumeUpload() {
  const {user,login}=useAuth();
  const [activeTab, setActiveTab] = useState("ats");

  const [file, setFile] = useState(null);

  const [analysis, setAnalysis] = useState(null);

  const [jobDescription, setJobDescription] =
    useState("");

  const [targetRole, setTargetRole] =
    useState("Software Engineer");
  const [tailoring, setTailoring] = useState(false);

  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const handleFileSelect = async (
    selectedFile
  ) => {
    try {
      const response = await uploadResume(
        selectedFile
      );

      login({...user,filename:response.filename})
      setFile({
        ...response,
        file: selectedFile,
      });

      setAnalysis(null);

      toast.success("Resume uploaded!");
    } catch (error) {
      toast.error(
        error.response?.data?.detail ||
        "Upload failed."
      );
    }
  };

  const handleDelete = async () => {
    try{await api.delete("/resume")}catch{return toast.error("Unable to remove resume.")}
    setFile(null);login({...user,filename:null});
    setAnalysis(null);
    setJobDescription("");

    toast.success("Resume removed.");
  };

  const handleATS = async () => {
    try {
      setLoading(true);

      const result = await analyzeATS(
        targetRole
      );

      setAnalysis(result);

      toast.success(
        "ATS Analysis Complete!"
      );
    } catch (error) {
      toast.error(
        error.response?.data?.detail ||
        "Analysis failed."
      );
    } finally {
      setLoading(false);
    }
  };

  const handleMatch = async () => {
    if (!jobDescription.trim()) {
      toast.error(
        "Paste a Job Description."
      );
      return;
    }

    try {
      setLoading(true);

      const result = await analyzeMatch(
        jobDescription,targetRole
      );

      setAnalysis(result);

      toast.success("Resume Matched!");
    } catch (error) {
      toast.error(
        error.response?.data?.detail ||
        "Match failed."
      );
    } finally {
      setLoading(false);
    }
  };
  const handleTailor = async () => {
  if (!jobDescription.trim()) {
    toast.error("Paste a Job Description.");
    return;
  }

  try {
    setTailoring(true);

    const result = await tailorResume(
      jobDescription,targetRole
    );

    navigate(
      "/tailored-resume",
      {
        state: result,
      }
    );

    toast.success(
      result.tailored_resume.source==="local"?"Local resume excerpts ready":"Resume Tailored Successfully!"
    );

  } catch (error) {

    toast.error(
      error.response?.data?.detail ||
      "Tailoring failed."
    );

  } finally {

    setTailoring(false);

  }
};

  return (
    <DashboardLayout>
      <div className="mx-auto max-w-7xl space-y-8">

        <div>
          <h1 className="text-4xl font-bold">
            Resume Analyzer
          </h1>

          <p className="mt-2 text-slate-500">
            Analyze your resume using ATS
            standards or compare it against a
            Job Description.
          </p>
        </div>

        <AnalysisTabs
          activeTab={activeTab}
          onTabChange={(tab) => {
            setActiveTab(tab);
            setAnalysis(null);
          }}
        />

        {!file ? (
          <UploadZone
            onFileSelect={handleFileSelect}
          />
        ) : (
          <>
            <FileCard
              file={file}
              onDelete={handleDelete}
              onAnalyze={
                activeTab === "ats"
                  ? handleATS
                  : handleMatch
              }
              analyzing={loading}
              activeTab={activeTab}
              targetRole={targetRole}
              setTargetRole={role=>{setTargetRole(role);setAnalysis(null)}}
            />

           {activeTab === "match" && (
  <>
    <JobDescriptionCard
      value={jobDescription}
      onChange={value=>{setJobDescription(value);setAnalysis(null)}}
      onAnalyze={handleMatch}
      loading={loading}
    />

    {analysis && (
      <div className="mt-4 flex justify-end">
        <button
          onClick={handleTailor}
          disabled={tailoring}
          className="
            rounded-2xl
            bg-violet-600
            px-6
            py-3
            font-semibold
            text-white
            transition
            hover:bg-violet-700
            disabled:opacity-60
          "
        >
          {tailoring
            ? "Tailoring..."
            : "✨ Tailor Resume"}
        </button>
      </div>
    )}
  </>
)}
          </>
        )}

        {analysis && <ResumePlan analysis={analysis}/>}
        {/* ATS RESULTS */}

        {analysis &&
          activeTab === "ats" && (
            <div className="space-y-6">

              <ATSScoreCard
                score={analysis.ats_score}
              />



              <ResumeSummary
                local={!analysis.source} overview={analysis.overview}
                strengths={analysis.strengths}
                priorityImprovements={analysis.priority_improvements}
                nextSteps={analysis.next_steps}
                interviewReadiness={analysis.interview_readiness}
                motivation={analysis.motivation}
              />

            </div>
          )}
        {/* RESUME VS JOB DESCRIPTION RESULTS */}

        {analysis &&
          activeTab === "match" && (
            <div className="space-y-6">

              <ATSScoreCard
                score={
                  analysis.overall_match
                }
                match
                skillMatch={
                  analysis.skill_match
                }
              />

              <MatchBreakdown
                breakdown={
                  analysis.breakdown
                }
              />



              {analysis.extra_skills &&
                analysis.extra_skills.length >
                0 && (
                  <SkillsCard
                    title="Additional Skills"
                    subtitle="Skills found in your resume but not identified in the job description"
                    skills={
                      analysis.extra_skills
                    }
                    color="purple"
                  />
                )}

                            <ResumeSummary
                local={!analysis.source} overview={analysis.overview}
                strengths={analysis.strengths}
                priorityImprovements={
                  analysis.priority_improvements
                }
                nextSteps={analysis.next_steps}
                interviewReadiness={
                  analysis.interview_readiness
                }
                motivation={analysis.motivation}
              />

            </div>
          )}

      </div>
    </DashboardLayout>
  );
}

export default ResumeUpload;