import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { Compass, Lock, ArrowRight } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { extractApiError } from '../../api/client';

interface LoginForm {
  username: string;
  password: string;
}

const DEMO_ACCOUNTS = [
  { label: 'Super Admin', username: 'superadmin', pass: 'Admin@2026!' },
  { label: 'Traffic Control Admin', username: 'traffic_admin', pass: 'Traffic@2026!' },
  { label: 'Operations Officer', username: 'ops_officer', pass: 'Officer@2026!' },
  { label: 'Road Safety Analyst', username: 'safety_analyst', pass: 'Safety@2026!' },
  { label: 'Data Scientist', username: 'data_scientist', pass: 'Science@2026!' },
  { label: 'Public Citizen', username: 'citizen_user', pass: 'Citizen@2026!' },
];

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<LoginForm>();

  const onSubmit = async (data: LoginForm) => {
    setSubmitting(true);
    try {
      const user = await login(data.username, data.password);
      addToast(`Signed in as ${user.full_name} (${user.role_name})`, 'success');
      navigate('/dashboard');
    } catch (err) {
      addToast(extractApiError(err, 'Invalid credentials'), 'error');
    } finally {
      setSubmitting(false);
    }
  };

  const quickFillAndLogin = async (username: string, pass: string) => {
    setValue('username', username);
    setValue('password', pass);
    await onSubmit({ username, password: pass });
  };

  return (
    <div className="min-h-screen bg-[#F7F7F5] flex flex-col justify-center py-10 px-4">
      <div className="max-w-md w-full mx-auto">
        <Link to="/" className="flex items-center justify-center gap-2.5 mb-6">
          <div className="w-9 h-9 rounded-lg bg-teal-700 text-white flex items-center justify-center">
            <Compass className="w-5 h-5" />
          </div>
          <span className="text-lg font-bold text-gray-900">Vijayawada TrafficIQ</span>
        </Link>

        <div className="saas-card p-6 sm:p-8">
          <div className="mb-5">
            <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
              <Lock className="w-4 h-4 text-teal-700" />
              Sign in to Intelligence Platform
            </h1>
            <p className="text-xs text-gray-500 mt-1">
              JWT-authenticated access with role-based permissions.
            </p>
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">
                Username or Email
              </label>
              <input
                className="saas-input"
                placeholder="e.g., superadmin"
                {...register('username', { required: 'Username or email is required' })}
              />
              {errors.username && (
                <p className="text-xs text-red-600 mt-1">{errors.username.message}</p>
              )}
            </div>

            <div>
              <div className="flex items-center justify-between mb-1">
                <label className="block text-xs font-semibold text-gray-700">Password</label>
                <Link to="/forgot-password" className="text-xs text-teal-700 hover:underline">
                  Forgot password?
                </Link>
              </div>
              <input
                type="password"
                className="saas-input"
                placeholder="Enter your password"
                {...register('password', { required: 'Password is required' })}
              />
              {errors.password && (
                <p className="text-xs text-red-600 mt-1">{errors.password.message}</p>
              )}
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
              {submitting ? 'Signing in...' : 'Sign in'} <ArrowRight className="w-4 h-4" />
            </button>
          </form>

          <p className="text-xs text-center text-gray-500 mt-4">
            Need a citizen account?{' '}
            <Link to="/register" className="text-teal-700 font-semibold hover:underline">
              Register public access
            </Link>
          </p>

          <div className="mt-6 pt-5 border-t border-gray-200">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-gray-500 mb-2.5">
              Demo Role Accounts (Evaluates RBAC Permissions)
            </p>
            <div className="grid grid-cols-2 gap-2">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.username}
                  type="button"
                  disabled={submitting}
                  onClick={() => quickFillAndLogin(acc.username, acc.pass)}
                  className="text-left px-2.5 py-2 rounded-lg border border-gray-200 bg-gray-50 hover:border-teal-600 hover:bg-teal-50/40 transition-colors"
                >
                  <p className="text-xs font-semibold text-gray-900 truncate">{acc.label}</p>
                  <p className="text-[11px] font-mono text-gray-500 truncate">{acc.username}</p>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
