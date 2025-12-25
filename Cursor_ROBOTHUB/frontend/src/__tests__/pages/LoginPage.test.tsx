import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { BrowserRouter } from 'react-router-dom';
import { Provider } from 'react-redux';
import { configureStore } from '@reduxjs/toolkit';
import LoginPage from '@/pages/public/LoginPage';
import authReducer from '@/store/authSlice';

// Mock the API
vi.mock('@/services/api', () => ({
  authApi: {
    login: vi.fn(),
  },
}));

const createMockStore = () => {
  return configureStore({
    reducer: {
      auth: authReducer,
    },
  });
};

const renderWithProviders = (ui: React.ReactElement) => {
  const store = createMockStore();
  return render(
    <Provider store={store}>
      <BrowserRouter>
        {ui}
      </BrowserRouter>
    </Provider>
  );
};

describe('LoginPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders login form', () => {
    renderWithProviders(<LoginPage />);

    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /sign in|login/i })).toBeInTheDocument();
  });

  it('shows validation errors for empty fields', async () => {
    renderWithProviders(<LoginPage />);

    const submitButton = screen.getByRole('button', { name: /sign in|login/i });
    fireEvent.click(submitButton);

    await waitFor(() => {
      // Expect validation messages
      expect(screen.getByText(/email.*required|please.*email/i)).toBeInTheDocument();
    });
  });

  it('shows validation error for invalid email', async () => {
    const user = userEvent.setup();
    renderWithProviders(<LoginPage />);

    const emailInput = screen.getByLabelText(/email/i);
    await user.type(emailInput, 'invalid-email');

    const submitButton = screen.getByRole('button', { name: /sign in|login/i });
    await user.click(submitButton);

    await waitFor(() => {
      expect(screen.getByText(/valid.*email|invalid.*email/i)).toBeInTheDocument();
    });
  });

  it('submits form with valid credentials', async () => {
    const user = userEvent.setup();
    const { authApi } = await import('@/services/api');
    (authApi.login as any).mockResolvedValue({
      success: true,
      access_token: 'test-token',
      user: { id: '123', email: 'test@example.com' },
    });

    renderWithProviders(<LoginPage />);

    const emailInput = screen.getByLabelText(/email/i);
    const passwordInput = screen.getByLabelText(/password/i);
    const submitButton = screen.getByRole('button', { name: /sign in|login/i });

    await user.type(emailInput, 'test@example.com');
    await user.type(passwordInput, 'Password123!');
    await user.click(submitButton);

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith({
        email: 'test@example.com',
        password: 'Password123!',
      });
    });
  });

  it('shows error message on failed login', async () => {
    const user = userEvent.setup();
    const { authApi } = await import('@/services/api');
    (authApi.login as any).mockRejectedValue(new Error('Invalid credentials'));

    renderWithProviders(<LoginPage />);

    const emailInput = screen.getByLabelText(/email/i);
    const passwordInput = screen.getByLabelText(/password/i);
    const submitButton = screen.getByRole('button', { name: /sign in|login/i });

    await user.type(emailInput, 'test@example.com');
    await user.type(passwordInput, 'wrongpassword');
    await user.click(submitButton);

    await waitFor(() => {
      expect(screen.getByText(/invalid.*credentials|error|failed/i)).toBeInTheDocument();
    });
  });

  it('has link to register page', () => {
    renderWithProviders(<LoginPage />);

    const registerLink = screen.getByRole('link', { name: /register|sign up|create account/i });
    expect(registerLink).toBeInTheDocument();
    expect(registerLink).toHaveAttribute('href', '/register');
  });

  it('has link to forgot password', () => {
    renderWithProviders(<LoginPage />);

    const forgotLink = screen.getByRole('link', { name: /forgot.*password/i });
    expect(forgotLink).toBeInTheDocument();
  });
});

