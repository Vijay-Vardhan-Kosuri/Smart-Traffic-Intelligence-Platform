import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { KeyRound } from 'lucide-react';
import { apiClient, extractApiError } from '../../api/client';
import { useToast } from '../../context/ToastContext';

export const ForgotPasswordPage: React.FC = () => {
  const { addToast } = useToast();
  const [email, setEmail] = useState('');
  const [resetToken, setResetToken] = useState<string | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [done, setDone] = useState(false);

  const requestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiClient.post('/auth/forgot-password/', { email });
      addToast(res.data.message, 'info');
      if (res.data.dev_reset_token) {
        setResetToken(res.data.dev_reset_token);
      }
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  const confirmReset = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const res = await apiClient.post('/auth/reset-password/', {
        token: resetToken,
        new_password: newPassword,
      });
      addToast(res.data.message, 'success');
      setDone(true);
    } catch (err) {
      addToast(extractApiError(err), 'error');
    }
  };

  return (
    <div className="min-h-screen bg-[#F7F7F5] flex items-center justify-center px-4">
      <div className="saas-card max-w-md w-full p-6 sm:p-8">
        <h1 className="text-lg font-bold text-gray-900 flex items-center gap-2">
          <KeyRound className="w-4 h-4 text-teal-700" /> Password Recovery
        </h1>
        {!resetToken ? (
          <form onSubmit={requestReset} className="space-y-4 mt-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Registered Email Address
              </label>
              <input
                type="email"
                required
                className="saas-input"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@vijayawadatraffic.in"
              />
            </div>
            <button type="submit" className="btn-primary w-full">
              Generate Reset Token
            </button>
          </form>
        ) : !done ? (
          <form onSubmit={confirmReset} className="space-y-4 mt-4">
            <div className="p-3 rounded-lg bg-teal-50 border border-teal-200 text-xs text-teal-900">
              Reset token issued (development display): <code className="font-mono break-all">{resetToken}</code>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                New Password (min 8 chars)
              </label>
              <input
                type="password"
                required
                minLength={8}
                className="saas-input"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
              />
            </div>
            <button type="submit" className="btn-primary w-full">
              Confirm Password Reset
            </button>
          </form>
        ) : (
          <div className="mt-4 space-y-3">
            <p className="text-sm text-emerald-700 font-medium">
              Your password has been updated.
            </p>
            <Link to="/login" className="btn-primary w-full">
              Return to Sign in
            </Link>
          </div>
        )}
        <p className="text-xs text-center text-gray-500 mt-4">
          <Link to="/login" className="text-teal-700 hover:underline">
            Back to login
          </Link>
        </p>
      </div>
    </div>
  );
};
