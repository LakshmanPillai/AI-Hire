import BehaviorInsights from "../components/interview/BehaviorInsights";
import {useEffect,useState} from "react"
import {getHistoryReport} from "../services/interview/historyService"
import {
  Award,
  Brain,
  CheckCircle,
  Download,
  Lightbulb,
  TrendingUp,
  UserCheck,
} from "lucide-react";
import { useNavigate } from "react-router-dom";
import { useInterviewContext } from "../context/interview/InterviewContext";
import { downloadInterviewReport } from "../services/pdf/reportPdfService";
function ScoreCard({
  title,
  value,
  icon,
  color,
}) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow-md border border-slate-200">
      <div className="flex items-center justify-between">

        <div>

          <p className="text-sm text-slate-500">
            {title}
          </p>

          <h2 className="mt-2 text-3xl font-bold">
            {value == null ? "—" : value+"%"}
          </h2>

        </div>

        <div
          className={`rounded-xl p-4 ${color}`}
        >
          {icon}
        </div>

      </div>

      <div className="mt-5 h-3 w-full rounded-full bg-slate-200">

        <div
          className="h-3 rounded-full bg-indigo-600"
          style={{
            width: (value ?? 0)+"%",
          }}
        />

      </div>
    </div>
  );
}

function Report() {
  const navigate = useNavigate();
  const {
    finalReport,
    behaviorSummary,
    behaviorPrediction,
  } = useInterviewContext();

  const ctx=useInterviewContext()
  const id=new URLSearchParams(location.search).get("id")
  const [error,setError]=useState(false)
  useEffect(()=>{
    if(!id||id===finalReport?.id)return
    let active=true
    getHistoryReport(encodeURIComponent(id)).then(report=>{
      if(!active)return
      ctx.setFinalReport({...report,id})
      ctx.setBehaviorSummary(report.behaviorSummary??null)
      ctx.setBehaviorPrediction(report.behaviorPrediction??null)
    }).catch(()=>setError(true))
    return ()=>{active=false}
  },[id,finalReport?.id])
  if(id&&id!==finalReport?.id)return <div className="p-12">{error?<a href="/history">Report unavailable. Return to history</a>:"Loading report…"}</div>
  if (!finalReport) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-100">

        <div className="rounded-2xl bg-white p-10 shadow-lg">

          <h1 className="text-2xl font-bold">
            No Interview Report Found
          </h1>

          <p className="mt-3 text-slate-500">
            Complete an interview to
            generate your personalized AI
            report.
          </p>

        </div>

      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-100 py-10">

      <div className="mx-auto max-w-7xl px-6">

        {/* Header */}

        <div className="mb-10 rounded-3xl bg-gradient-to-r from-indigo-600 to-violet-600 p-10 text-white shadow-xl">

          <h1 className="text-4xl font-bold">
            🎉 Interview Completed
          </h1>

          <p className="mt-3 text-lg text-indigo-100">
            {finalReport.source==="local"?"Local practice review · AI scores unavailable.":"Here's your personalized AI interview performance report."}
          </p>

        </div>

        {/* Overall Score */}

        <div className="mb-10 rounded-3xl bg-white p-10 shadow-md">

          <p className="text-lg text-slate-500">
            Overall Performance
          </p>

          <h1 className="mt-2 text-7xl font-extrabold text-indigo-600">
            {finalReport.overallScore ?? "Practice"}
            {finalReport.overallScore!=null && <span className="text-4xl">/100</span>}
          </h1>

        </div>

        {/* Score Cards */}

        <div className="grid gap-6 md:grid-cols-2 xl:grid-cols-4">

          <ScoreCard
            title="Technical Skills"
            value={
              finalReport.technicalScore
            }
            color="bg-blue-100"
            icon={
              <Brain
                className="text-blue-600"
                size={30}
              />
            }
          />

          <ScoreCard
            title="Communication"
            value={
              finalReport.communicationScore
            }
            color="bg-green-100"
            icon={
              <TrendingUp
                className="text-green-600"
                size={30}
              />
            }
          />

          <ScoreCard
            title="Interview Presence"
            value={
              finalReport.interviewPresence
            }
            color="bg-orange-100"
            icon={
              <UserCheck
                className="text-orange-600"
                size={30}
              />
            }
          />

          <ScoreCard
            title="Resume Alignment"
            value={
              finalReport.resumeAlignment
            }
            color="bg-purple-100"
            icon={
              <Award
                className="text-purple-600"
                size={30}
              />
            }
          />

        </div>
        <p className="mt-4 text-sm text-slate-500">Presence uses head orientation relative to the camera. Resume alignment shows how many skills mentioned in your answers also appear on your resume. A dash means the measurement is unavailable.</p>
        <BehaviorInsights report={finalReport}/>
        {/* Two Columns */}

        <div className="mt-10 grid gap-8 lg:grid-cols-2">

          {/* Strengths */}

          <div className="rounded-3xl bg-white p-8 shadow-md">

            <h2 className="mb-6 flex items-center gap-3 text-2xl font-bold">

              <CheckCircle className="text-emerald-600" />

              Strengths

            </h2>

            <div className="space-y-4">

              {finalReport.strengths.map(
                (
                  strength,
                  index
                ) => (
                  <div
                    key={index}
                    className="rounded-xl bg-emerald-50 p-4"
                  >
                    ✓ {strength}
                  </div>
                )
              )}

            </div>

          </div>

          {/* Improvements */}

          <div className="rounded-3xl bg-white p-8 shadow-md">

            <h2 className="mb-6 flex items-center gap-3 text-2xl font-bold">

              <Lightbulb className="text-yellow-500" />

              Areas to Improve

            </h2>

            <div className="space-y-4">

              {finalReport.improvements.map(
                (
                  improvement,
                  index
                ) => (
                  <div
                    key={index}
                    className="rounded-xl bg-yellow-50 p-4"
                  >
                    • {improvement}
                  </div>
                )
              )}

            </div>

          </div>

        </div>

        {/* Summary */}

        <div className="mt-10 rounded-3xl bg-white p-8 shadow-md">

          <h2 className="mb-5 text-2xl font-bold">
            AI Summary
          </h2>

          <p className="leading-8 text-slate-700">
            {finalReport.summary}
          </p>

        </div>

        {/* Readiness */}

        <div className="mt-10 rounded-3xl bg-gradient-to-r from-emerald-500 to-teal-600 p-8 text-white shadow-xl">

          <h2 className="text-2xl font-bold">
            Interview Readiness
          </h2>

          <p className="mt-4 text-lg leading-8">
            {
              finalReport.interviewReadiness
            }
          </p>

        </div>

        {/* Buttons */}

        {finalReport.feedback?.length>0 && <details open className="mt-8 rounded-3xl bg-white p-7 shadow-md">
          <summary className="cursor-pointer font-semibold">Review answers</summary>
          {finalReport.feedback.map((tip,i)=><div key={i} className="mt-5">
            <strong>{finalReport.questions[i]}</strong>
            <p className="my-2 whitespace-pre-wrap break-words"><b>Your answer</b> · {finalReport.answers[i]||"Code only"}</p>
            {finalReport.snippets?.[i]?.code && <div className="my-3 rounded-xl bg-slate-900 p-4 text-white"><span className="text-sm text-violet-200">{finalReport.snippets[i].language}</span><pre className="mt-2 overflow-x-auto text-sm">{finalReport.snippets[i].code}</pre></div>}
            <p className="text-indigo-700">{tip}</p>
          </div>)}</details>}
        <div className="mt-10 flex flex-wrap gap-5">

          <button
            onClick={() =>
              downloadInterviewReport({
                ...finalReport,
                behaviorSummary,
                behaviorPrediction,
              })
            }
            className="flex items-center gap-3 rounded-xl bg-indigo-600 px-8 py-4 font-semibold text-white transition hover:bg-indigo-700"
          >
            <Download size={20} />

            Download Report
          </button>

          <button
            onClick={() => navigate("/history")}
            className="rounded-xl border-2 border-blue-600 px-6 py-3 font-semibold text-blue-600 hover:bg-blue-600 hover:text-white transition"
          >
            View Interview History
          </button>

        </div>

      </div>

    </div>
  );
}

export default Report;