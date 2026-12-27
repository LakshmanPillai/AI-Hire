import { useEffect, useState } from "react";
import {useNavigate} from "react-router-dom";
import {useInterviewContext} from "../context/interview/InterviewContext";
import { getHistory,getHistoryReport } from "../services/interview/historyService";

function InterviewHistory() {
  const navigate=useNavigate();
  const ctx=useInterviewContext();
  const [history, setHistory] = useState([]);

  useEffect(() => {
    async function loadHistory() {
      const data = await getHistory();
      setHistory(data);
    }

    loadHistory();
  }, []);

  return (
    <div className="max-w-6xl mx-auto p-8">
      <button className="mb-4 text-blue-600" onClick={()=>navigate("/dashboard")}>Back to dashboard</button>
      <h1 className="text-4xl font-bold mb-8">
        Interview History
      </h1>

      <div className="space-y-5">
        {history.map((item) => (
          <div
            key={item.id}
            className="bg-white rounded-2xl shadow-lg p-6"
          >
            <h2 className="text-2xl font-semibold">
              {item.role}
            </h2>

            <p className="text-gray-500 mt-2">
              {new Date(item.createdAt).toLocaleString()}
            </p>

            <button className="mt-3 text-blue-600" onClick={async()=>{
              const report=await getHistoryReport(item.id)
              ctx.setFinalReport({...report,id:item.id});ctx.setBehaviorSummary(report.behaviorSummary??null);ctx.setBehaviorPrediction(report.behaviorPrediction??null);navigate("/report?id="+item.id)
            }}>View report</button>
            <div className="flex gap-8 mt-5">
              <div>
                <p className="text-gray-500">Overall</p>
                <p className="text-2xl font-bold">
                  {item.overallScore ?? "—"}
                </p>
              </div>

              <div>
                <p className="text-gray-500">Technical</p>
                <p className="text-2xl font-bold">
                  {item.technicalScore ?? "—"}
                </p>
              </div>

              <div>
                <p className="text-gray-500">
                  Communication
                </p>
                <p className="text-2xl font-bold">
                  {item.communicationScore ?? "—"}
                </p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default InterviewHistory;