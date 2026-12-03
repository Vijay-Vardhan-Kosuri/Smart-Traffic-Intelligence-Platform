import React, { useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { Compass, UserPlus } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import { useToast } from '../../context/ToastContext';
import { extractApiError } from '../../api/client';

interface RegisterForm {
  username: string;
  email: string;
  full_name: string;
  phone: string;
  password: string;
  confirm_password: string;
}

export const RegisterPage: React.FC = () => {
  const { register: registerUser } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();
  const [submitting, setSubmitting] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterForm>();

  const onSubmit = async (data: RegisterForm) => {
    setSubmitting(true);
    try {
      await registerUser(data);
      addToast('Public citizen account created successfully.', 'success');
      navigate('/dashboard');
    } catch (err) {
      addToast(extractApiError(err, 'Registration failed'), 'error');
    } finally {
      setSubmitting(false);
    }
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
          <h1 className="text-xl font-bold text-gray-900 flex items-center gap-2">
            <UserPlus className="w-4 h-4 text-teal-700" />
            Register Public Citizen Account
          </h1>
          <p className="text-xs text-gray-500 mt-1 mb-5">
            Grants Public User access to corridor conditions, route advice, and incident reporting.
          </p>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-3.5">
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Full Name</label>
              <input
                className="saas-input"
                {...register('full_name', { required: 'Full name is required' })}
              />
              {errors.full_name && <p className="text-xs text-red-600 mt-1">{errors.full_name.message}</p>}
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Username</label>
                <input
                  className="saas-input"
                  {...register('username', { required: 'Username is required' })}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Phone</label>
                <input className="saas-input" {...register('phone')} />
              </div>
            </div>
            <div>
              <label className="block text-xs font-semibold text-gray-700 mb-1">Email</label>
              <input
                type="email"
                className="saas-input"
                {...register('email', { required: 'Email is required' })}
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Password</label>
                <input
                  type="password"
                  className="saas-input"
                  {...register('password', { required: true, minLength: 8 })}
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-gray-700 mb-1">Confirm</label>
                <input
                  type="password"
                  className="saas-input"
                  {...register('confirm_password', { required: true })}
                />
              </div>
            </div>

            <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5 mt-2">
              {submitting ? 'Creating Account...' : 'Create Citizen Account'}
            </button>
          </form>

          <p className="text-xs text-center text-gray-500 mt-4">
            Already registered?{' '}
            <Link to="/login" className="text-teal-700 font-semibold hover:underline">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
