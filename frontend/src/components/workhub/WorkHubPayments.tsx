import React, { useState } from 'react';
import { CreditCard, ShoppingCart, AlertTriangle, CheckCircle2, RefreshCw, Zap } from 'lucide-react';
import { workhubApi } from '../../services/api';

export const WorkHubPayments: React.FC = () => {
  const [items, setItems] = useState([
    {"id": "prod-1", "name": "Enterprise QA Cloud Runner (Product A)", "price": 100.0, "quantity": 1},
    {"id": "prod-2", "name": "Automated Security Vulnerability Scanner (Product B)", "price": 200.0, "quantity": 1},
    {"id": "prod-3", "name": "Continuous Chaos Injection Suite (Product C)", "price": 300.0, "quantity": 1}
  ]);

  const [calcResult, setCalcResult] = useState<any>(null);
  const [checkoutResult, setCheckoutResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [idempotencyKey, setIdempotencyKey] = useState('IDEMP-TEST-KEY-2026');

  const handleCalculate = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await workhubApi.calculateCart(items);
      setCalcResult(res.data);
    } catch (err: any) {
      setErrorMsg(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCheckout = async (replay: boolean = false) => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const keyToUse = replay ? idempotencyKey : `IDEMP-${Date.now()}`;
      if (!replay) setIdempotencyKey(keyToUse);

      const res = await workhubApi.checkout(items, keyToUse);
      setCheckoutResult(res.data);
    } catch (err: any) {
      const detail = err.response?.data?.detail || err.response?.data?.error;
      const msg = typeof detail === 'object' ? `${detail.code}: ${detail.message}` : err.message;
      setErrorMsg(msg);
      setCheckoutResult(null);
    } finally {
      setLoading(false);
    }
  };

  const isMathMismatch = calcResult && calcResult.total !== 600.0;

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-white flex items-center gap-2">
          <CreditCard className="w-5 h-5 text-emerald-400" />
          Checkout & Business Logic Verification Lab
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Verifies arithmetic accuracy (Product A=₹100 + B=₹200 + C=₹300) and payment idempotency protection.
        </p>
      </div>

      {/* Cart Items Table */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-4 flex items-center gap-2">
          <ShoppingCart className="w-4 h-4 text-sky-400" />
          Selected Subscription Items
        </h3>

        <div className="divide-y divide-slate-800">
          {items.map((item, idx) => (
            <div key={item.id} className="py-3 flex items-center justify-between">
              <div>
                <p className="text-xs font-bold text-white">{item.name}</p>
                <p className="text-[10px] text-slate-500">Item ID: {item.id} | Qty: {item.quantity}</p>
              </div>
              <span className="text-xs font-mono font-bold text-white">₹{item.price.toFixed(2)}</span>
            </div>
          ))}
        </div>

        <div className="mt-4 pt-4 border-t border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <span className="text-xs text-slate-400">Expected Arithmetic Total: </span>
            <span className="text-sm font-mono font-bold text-emerald-400">₹600.00</span>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleCalculate}
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-bold text-white border border-slate-700 transition-all"
            >
              1. Calculate Total (API)
            </button>
            <button
              onClick={() => handleCheckout(false)}
              disabled={loading}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-bold text-white shadow-md shadow-emerald-600/20 transition-all"
            >
              2. Process Checkout
            </button>
          </div>
        </div>
      </div>

      {/* Arithmetic Mismatch Anomaly Card */}
      {calcResult && (
        <div className={`p-4 rounded-xl border transition-all ${
          isMathMismatch
            ? 'bg-rose-500/10 border-rose-500/30 text-rose-400'
            : 'bg-emerald-500/10 border-emerald-500/30 text-emerald-400'
        }`}>
          <div className="flex items-start gap-3">
            {isMathMismatch ? <AlertTriangle className="w-5 h-5 flex-shrink-0 mt-0.5" /> : <CheckCircle2 className="w-5 h-5 flex-shrink-0 mt-0.5" />}
            <div className="flex-1">
              <span className="text-xs font-bold uppercase tracking-wider">
                {isMathMismatch ? 'BUSINESS LOGIC ARITHMETIC MISMATCH DETECTED' : 'CALCULATION ACCURACY VERIFIED'}
              </span>
              <p className="text-xs mt-1">
                {isMathMismatch
                  ? `Backend calculated total is ₹${calcResult.total.toFixed(2)} vs expected ₹600.00 (+₹100 surcharge anomaly). Trace: Frontend -> Payments API -> Stale Surcharge Rule.`
                  : `Backend calculation matches expected sum exactly: ₹${calcResult.total.toFixed(2)}.`}
              </p>
            </div>
            <div className="text-right">
              <span className="text-sm font-mono font-extrabold">Calculated: ₹{calcResult.total.toFixed(2)}</span>
            </div>
          </div>
        </div>
      )}

      {/* Idempotency Demonstration Card */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <h3 className="text-xs font-bold text-slate-300 uppercase tracking-wider mb-2 flex items-center gap-2">
          <Zap className="w-4 h-4 text-amber-400" />
          Idempotency Replay Test
        </h3>
        <p className="text-xs text-slate-400 mb-4">
          Test duplicate network submission with the same idempotency token to verify zero duplicate charges.
        </p>

        <div className="flex flex-col sm:flex-row sm:items-center gap-3">
          <input
            type="text"
            value={idempotencyKey}
            onChange={(e) => setIdempotencyKey(e.target.value)}
            className="flex-1 px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono text-white focus:outline-none focus:border-sky-500"
          />
          <button
            onClick={() => handleCheckout(true)}
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-xs font-bold text-white shadow-md shadow-indigo-600/20 transition-all flex items-center gap-1.5"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Send Duplicate Replay
          </button>
        </div>

        {checkoutResult && (
          <div className="mt-4 p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs space-y-1">
            <p className="text-slate-300 font-semibold">{checkoutResult.message}</p>
            <div className="flex gap-4 text-[11px] font-mono text-slate-400 pt-1">
              <span>Order ID: #{checkoutResult.order_id}</span>
              <span>Txn: {checkoutResult.transaction_id}</span>
              <span className={checkoutResult.idempotent_replay ? 'text-amber-400 font-bold' : 'text-emerald-400 font-bold'}>
                Idempotent Replay: {String(checkoutResult.idempotent_replay)}
              </span>
            </div>
          </div>
        )}

        {errorMsg && (
          <div className="mt-4 p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-400 text-xs font-semibold">
            {errorMsg}
          </div>
        )}
      </div>
    </div>
  );
};
