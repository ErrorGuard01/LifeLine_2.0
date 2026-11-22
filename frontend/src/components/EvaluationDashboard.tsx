import React from 'react';
import { LineChart, CheckCircle2, TrendingUp, Zap, Sparkles, Globe, Heart } from 'lucide-react';

export const EvaluationDashboard: React.FC = () => {
  return (
    <div className="space-y-6">
      {/* Chapter 5 Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-slate-800 to-slate-900 border border-slate-700 rounded-2xl p-6 shadow-xl">
        <span className="text-xs font-bold uppercase tracking-widest text-red-400">Chapter 5 &bull; Results & Discussion</span>
        <h2 className="text-xl font-bold text-white mt-1">Experimental Performance & Baseline Comparison</h2>
        <p className="text-xs text-slate-400 mt-1 max-w-3xl">
          Evaluated across flood, fire, and earthquake disaster datasets against a normalized traditional call-center triage baseline.
        </p>
      </div>

      {/* Table 5.1 Metric Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-center">
          <div className="text-xs text-slate-400">Priority Accuracy</div>
          <div className="text-2xl font-black text-emerald-400 mt-1">93.4%</div>
          <div className="text-[10px] text-slate-500">5-level triage</div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-center">
          <div className="text-xs text-slate-400">Precision (P)</div>
          <div className="text-2xl font-black text-sky-400 mt-1">92.8%</div>
          <div className="text-[10px] text-slate-500">Positive predictive</div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-center">
          <div className="text-xs text-slate-400">Recall (R)</div>
          <div className="text-2xl font-black text-indigo-400 mt-1">91.9%</div>
          <div className="text-[10px] text-slate-500">Sensitivity rate</div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-center">
          <div className="text-xs text-slate-400">F1-Score</div>
          <div className="text-2xl font-black text-amber-400 mt-1">92.3%</div>
          <div className="text-[10px] text-slate-500">Harmonic mean</div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-center">
          <div className="text-xs text-slate-400">Duplicate Detection</div>
          <div className="text-2xl font-black text-purple-400 mt-1">89.7%</div>
          <div className="text-[10px] text-slate-500">S = &alpha;T + &beta;I + &gamma;G</div>
        </div>
        <div className="bg-slate-800 border border-slate-700 rounded-xl p-4 text-center">
          <div className="text-xs text-slate-400">Time Reduction</div>
          <div className="text-2xl font-black text-red-400 mt-1">38.6%</div>
          <div className="text-[10px] text-slate-500">Faster dispatch</div>
        </div>
      </div>

      {/* Figures 5.1 & 5.2 Visualizations */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Figure 5.1 */}
        <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex justify-between items-start">
            <div>
              <h3 className="font-bold text-white text-sm">Figure 5.1: Priority Classification Accuracy</h3>
              <p className="text-xs text-slate-400">Life Line vs. Traditional Approach (Estimated 65%)</p>
            </div>
            <span className="text-xs font-mono font-bold text-emerald-400">+28.4% gain</span>
          </div>

          <div className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs text-slate-300 mb-1">
                <span className="font-bold text-emerald-400">Life Line (Multimodal AI)</span>
                <span className="font-mono font-bold">93.4%</span>
              </div>
              <div className="w-full h-4 bg-slate-900 rounded-full overflow-hidden">
                <div className="h-full bg-emerald-500 rounded-full" style={{ width: '93.4%' }}></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs text-slate-300 mb-1">
                <span className="text-slate-400">Traditional Call-Center Triage</span>
                <span className="font-mono font-bold text-slate-400">65.0%</span>
              </div>
              <div className="w-full h-4 bg-slate-900 rounded-full overflow-hidden">
                <div className="h-full bg-blue-600 rounded-full" style={{ width: '65.0%' }}></div>
              </div>
            </div>
          </div>
        </div>

        {/* Figure 5.2 */}
        <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-6 shadow-xl space-y-4">
          <div className="flex justify-between items-start">
            <div>
              <h3 className="font-bold text-white text-sm">Figure 5.2: Relative Rescue Response Time</h3>
              <p className="text-xs text-slate-400">Normalized Baseline (100%) vs. Life Line (61.4%)</p>
            </div>
            <span className="text-xs font-mono font-bold text-red-400">-38.6% time</span>
          </div>

          <div className="space-y-3 pt-2">
            <div>
              <div className="flex justify-between text-xs text-slate-300 mb-1">
                <span className="text-slate-400">Traditional Normalized Baseline</span>
                <span className="font-mono font-bold text-slate-400">100.0%</span>
              </div>
              <div className="w-full h-4 bg-slate-900 rounded-full overflow-hidden">
                <div className="h-full bg-slate-500 rounded-full" style={{ width: '100%' }}></div>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs text-slate-300 mb-1">
                <span className="font-bold text-red-400">Life Line Response Time</span>
                <span className="font-mono font-bold">61.4%</span>
              </div>
              <div className="w-full h-4 bg-slate-900 rounded-full overflow-hidden">
                <div className="h-full bg-red-500 rounded-full" style={{ width: '61.4%' }}></div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Chapters 6 & 7: SDG Alignment & Human Values */}
      <div className="bg-slate-800/80 border border-slate-700 rounded-2xl p-6 shadow-xl space-y-4">
        <h3 className="text-base font-bold text-white flex items-center">
          <Globe className="w-5 h-5 text-emerald-400 mr-2" />
          Chapters 6 & 7: Societal Impact, SDGs & Universal Human Values
        </h3>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-2">
            <span className="font-bold text-amber-400 text-sm">Primary: UN SDG Target 11.5</span>
            <p className="text-slate-300">
              Significantly reduces disaster casualties and economic losses by ensuring critical Level 5 incidents receive immediate air/ground dispatch and avoiding redundant resource commitments.
            </p>
          </div>

          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-2">
            <span className="font-bold text-emerald-400 text-sm">Secondary: SDGs 3, 9, 13, 17</span>
            <p className="text-slate-300">
              Advance emergency healthcare readiness (SDG 3), resilient offline infrastructure (SDG 9), climate hazard mitigation (SDG 13), and multi-stakeholder coordination (SDG 17).
            </p>
          </div>

          <div className="p-4 rounded-xl bg-slate-900 border border-slate-800 space-y-2 md:col-span-2">
            <span className="font-bold text-sky-400 text-sm flex items-center">
              <Heart className="w-4 h-4 mr-1 text-pink-400" />
              Chapter 7: Universal Human Values & Harmony with Nature
            </span>
            <p className="text-slate-300">
              Achieves mutual fulfillment across the four natural orders: <strong>Human Order</strong> (lives protected through equitable 5-level prioritization), <strong>Material Order</strong> (fuel and medical supplies saved by eliminating duplicate missions), and <strong>Plant/Animal Orders</strong> (curbing environmental damage from unmanaged floods and hazardous fires).
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
