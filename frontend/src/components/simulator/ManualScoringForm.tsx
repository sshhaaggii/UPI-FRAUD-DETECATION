import React from 'react';
import { PlayCircle, Sparkles, AlertTriangle, ShieldCheck } from 'lucide-react';

interface ManualScoringFormProps {
  onSimulate: (payload: any) => Promise<void>;
  isLoading: boolean;
}

export const ManualScoringForm: React.FC<ManualScoringFormProps> = ({ onSimulate, isLoading }) => {
  const [senderVpa, setSenderVpa] = React.useState('priya.sharma@okhdfcbank');
  const [receiverVpa, setReceiverVpa] = React.useState('swiggy@icici');
  const [amount, setAmount] = React.useState<number>(450.0);
  const [channel, setChannel] = React.useState('P2M');
  const [city, setCity] = React.useState('Bengaluru');
  const [deviceChanged, setDeviceChanged] = React.useState(false);
  const [locationChanged, setLocationChanged] = React.useState(false);
  const [isNewRecipient, setIsNewRecipient] = React.useState(false);
  const [receiverRiskFlag, setReceiverRiskFlag] = React.useState(false);
  const [senderAvgAmount, setSenderAvgAmount] = React.useState(1200.0);
  const [velocity10m, setVelocity10m] = React.useState(0);
  const [errorMsg, setErrorMsg] = React.useState<string | null>(null);

  // Preset Fraud Scenarios for instant 1-click evaluation
  const scenarios = [
    {
      title: 'Normal Grocery / Dining',
      desc: 'Regular retail purchase on known device',
      apply: () => {
        setSenderVpa('rahul.sharma@okhdfcbank');
        setReceiverVpa('swiggy@icici');
        setAmount(380.0);
        setChannel('P2M');
        setCity('Bengaluru');
        setDeviceChanged(false);
        setLocationChanged(false);
        setIsNewRecipient(false);
        setReceiverRiskFlag(false);
        setSenderAvgAmount(1200.0);
        setVelocity10m(0);
      }
    },
    {
      title: 'Phishing QR Scam',
      desc: 'High value transfer to reported mule via QR scan',
      apply: () => {
        setSenderVpa('amit.kumar@paytm');
        setReceiverVpa('suspicious_lottery_992@ybl');
        setAmount(24999.0);
        setChannel('QR_CODE');
        setCity('Delhi');
        setDeviceChanged(false);
        setLocationChanged(false);
        setIsNewRecipient(true);
        setReceiverRiskFlag(true);
        setSenderAvgAmount(950.0);
        setVelocity10m(1);
      }
    },
    {
      title: 'Account Takeover Drain',
      desc: 'New device hardware token + geographic leap',
      apply: () => {
        setSenderVpa('sneha.patel@okaxis');
        setReceiverVpa('unknown_mule_404@upi');
        setAmount(89000.0);
        setChannel('P2P');
        setCity('Kolkata');
        setDeviceChanged(true);
        setLocationChanged(true);
        setIsNewRecipient(true);
        setReceiverRiskFlag(true);
        setSenderAvgAmount(1500.0);
        setVelocity10m(4);
      }
    },
    {
      title: 'High-Velocity Burst',
      desc: 'Automated script executing rapid drains',
      apply: () => {
        setSenderVpa('vikram.rao@okicici');
        setReceiverVpa('cashout_mule_101@ybl');
        setAmount(45000.0);
        setChannel('P2P');
        setCity('Mumbai');
        setDeviceChanged(false);
        setLocationChanged(false);
        setIsNewRecipient(true);
        setReceiverRiskFlag(true);
        setSenderAvgAmount(1800.0);
        setVelocity10m(6);
      }
    }
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg(null);

    if (amount <= 0 || amount > 500000) {
      setErrorMsg('Transaction amount must be between ₹1 and ₹500,000.');
      return;
    }
    if (!senderVpa.includes('@') || !receiverVpa.includes('@')) {
      setErrorMsg('VPAs must follow standard handle@bank format (e.g., user@okhdfcbank).');
      return;
    }

    const payload = {
      sender_vpa: senderVpa.trim(),
      receiver_vpa: receiverVpa.trim(),
      amount: Number(amount),
      channel,
      city,
      device_changed: deviceChanged,
      location_changed: locationChanged,
      is_new_recipient: isNewRecipient,
      receiver_risk_flag: receiverRiskFlag,
      sender_avg_amount_30d: Number(senderAvgAmount),
      simulated_velocity_10m: Number(velocity10m),
      scenario_type: amount > 50000 ? 'ACCOUNT_TAKEOVER' : velocity10m > 3 ? 'VELOCITY_BURST' : 'MANUAL_TEST'
    };

    try {
      await onSimulate(payload);
    } catch (err: any) {
      setErrorMsg(err.message || 'Scoring engine evaluation failed.');
    }
  };

  return (
    <div className="bg-slate-800/60 border border-slate-700/60 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 mb-4 border-b border-slate-700/60 gap-3">
        <div>
          <h3 className="text-base font-bold text-white flex items-center gap-2">
            <PlayCircle className="w-5 h-5 text-indigo-400" />
            <span>Interactive Transaction Simulator</span>
          </h3>
          <p className="text-xs text-slate-400 mt-0.5">
            Submit mock transaction parameters or test preset fraud scenarios against the hybrid risk engine.
          </p>
        </div>
        <div className="flex items-center gap-1.5 text-xs text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2.5 py-1 rounded-md">
          <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
          <span>Demo Simulation Mode</span>
        </div>
      </div>

      {/* Preset Scenario Buttons */}
      <div className="mb-5">
        <label className="block text-xs font-semibold text-slate-400 uppercase tracking-wider mb-2">
          One-Click Test Scenarios:
        </label>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {scenarios.map((sc, idx) => (
            <button
              key={idx}
              type="button"
              onClick={sc.apply}
              className="text-left p-3 rounded-lg bg-slate-900/60 hover:bg-slate-900 border border-slate-800 hover:border-indigo-500/50 transition-all group"
            >
              <div className="font-semibold text-xs text-white group-hover:text-indigo-400 flex items-center gap-1">
                <Sparkles className="w-3 h-3 text-indigo-400" />
                <span>{sc.title}</span>
              </div>
              <p className="text-[11px] text-slate-400 mt-1">{sc.desc}</p>
            </button>
          ))}
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 mb-4 rounded-lg bg-rose-500/15 border border-rose-500/30 text-rose-300 text-xs">
          {errorMsg}
        </div>
      )}

      {/* Manual Input Form */}
      <form onSubmit={handleSubmit} className="space-y-4 text-xs">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-slate-400 mb-1 font-medium">Payer VPA Handle:</label>
            <input
              type="text"
              required
              value={senderVpa}
              onChange={(e) => setSenderVpa(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1 font-medium">Payee VPA Handle:</label>
            <input
              type="text"
              required
              value={receiverVpa}
              onChange={(e) => setReceiverVpa(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white font-mono focus:outline-none focus:border-indigo-500"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1 font-medium">Amount (₹ INR):</label>
            <input
              type="number"
              step="0.01"
              min="1"
              max="500000"
              required
              value={amount}
              onChange={(e) => setAmount(parseFloat(e.target.value) || 0)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white font-bold focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <div>
            <label className="block text-slate-400 mb-1 font-medium">Payment Channel:</label>
            <select
              value={channel}
              onChange={(e) => setChannel(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
            >
              <option value="P2P">P2P (Peer-to-Peer Transfer)</option>
              <option value="P2M">P2M (Merchant Payment)</option>
              <option value="QR_CODE">QR Code Scan & Pay</option>
              <option value="COLLECT_REQUEST">Collect / Mandate Request</option>
            </select>
          </div>
          <div>
            <label className="block text-slate-400 mb-1 font-medium">Origin City:</label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>
          <div>
            <label className="block text-slate-400 mb-1 font-medium">Sender 30-Day Avg Amount (₹):</label>
            <input
              type="number"
              min="10"
              value={senderAvgAmount}
              onChange={(e) => setSenderAvgAmount(parseFloat(e.target.value) || 1200)}
              className="w-full bg-slate-900 border border-slate-700 rounded-lg px-3 py-2 text-white focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>

        {/* Behavioral Indicator Toggles */}
        <div className="p-3.5 bg-slate-900/60 border border-slate-800 rounded-lg">
          <div className="text-slate-400 font-medium mb-2.5">Simulated Risk Signals & Anomalies:</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <label className="flex items-center gap-2 cursor-pointer text-slate-300">
              <input
                type="checkbox"
                checked={deviceChanged}
                onChange={(e) => setDeviceChanged(e.target.checked)}
                className="rounded bg-slate-800 border-slate-700 text-indigo-500 focus:ring-0"
              />
              <span>New Device Token</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer text-slate-300">
              <input
                type="checkbox"
                checked={locationChanged}
                onChange={(e) => setLocationChanged(e.target.checked)}
                className="rounded bg-slate-800 border-slate-700 text-indigo-500 focus:ring-0"
              />
              <span>Location / Geo Leap</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer text-slate-300">
              <input
                type="checkbox"
                checked={isNewRecipient}
                onChange={(e) => setIsNewRecipient(e.target.checked)}
                className="rounded bg-slate-800 border-slate-700 text-indigo-500 focus:ring-0"
              />
              <span>First-Time Recipient</span>
            </label>
            <label className="flex items-center gap-2 cursor-pointer text-rose-300 font-semibold">
              <input
                type="checkbox"
                checked={receiverRiskFlag}
                onChange={(e) => setReceiverRiskFlag(e.target.checked)}
                className="rounded bg-slate-800 border-slate-700 text-rose-500 focus:ring-0"
              />
              <span>Flagged Mule Payee</span>
            </label>
          </div>

          <div className="mt-3 pt-3 border-t border-slate-800 flex items-center gap-4">
            <span className="text-slate-400 whitespace-nowrap">10-Minute Velocity Burst:</span>
            <input
              type="range"
              min="0"
              max="10"
              value={velocity10m}
              onChange={(e) => setVelocity10m(parseInt(e.target.value) || 0)}
              className="w-48 accent-indigo-500"
            />
            <span className="font-mono font-bold text-white">{velocity10m} txns</span>
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            type="submit"
            disabled={isLoading}
            className="flex items-center gap-2 px-5 py-2.5 rounded-lg text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/20 disabled:opacity-50 transition-all"
          >
            <PlayCircle className="w-4 h-4" />
            <span>{isLoading ? 'Evaluating Risk...' : 'Evaluate Transaction Risk'}</span>
          </button>
        </div>
      </form>
    </div>
  );
};
