import { ArrowRight, LockKeyhole } from 'lucide-react';
import { useEffect, useId, useRef, useState } from 'react';
import { getPreviewLoginCredentials, signIn } from './api.js';

export default function SignIn({ headingRef, onSignedIn }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [invalidField, setInvalidField] = useState('');
  const [previewCredentials, setPreviewCredentials] = useState(null);
  const emailRef = useRef(null);
  const passwordRef = useRef(null);
  const errorId = useId();

  useEffect(() => {
    let active = true;

    getPreviewLoginCredentials().then((credentials) => {
      if (active) {
        setPreviewCredentials(credentials);
      }
    });

    return () => {
      active = false;
    };
  }, []);

  function markInvalid(field, nextMessage) {
    setInvalidField(field);
    setMessage(nextMessage);

    if (field === 'email') {
      emailRef.current?.focus();
    } else {
      passwordRef.current?.focus();
    }
  }

  function validateForm() {
    if (email.trim() === '') {
      markInvalid('email', 'Enter your work email.');
      return false;
    }

    if (!emailRef.current?.validity.valid) {
      markInvalid('email', 'Enter a valid work email.');
      return false;
    }

    if (password === '') {
      markInvalid('password', 'Enter your password.');
      return false;
    }

    return true;
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (busy || !validateForm()) {
      return;
    }

    setBusy(true);
    setMessage('');
    setInvalidField('');

    try {
      await signIn(email, password);
      await onSignedIn();
    } catch (error) {
      setMessage(error.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="sign-layout" aria-labelledby="screen-heading">
      <div className="hero-panel" aria-hidden="true">
        <div>
          <p className="eyebrow">Your private workspace</p>
          <p className="hero-title">Keep track of what&rsquo;s next.</p>
          <p>Capture work tasks and see what is still open, all in one place.</p>
        </div>
        <div className="hero-art">
          <div className="art-card">
            <span />
            <span />
            <span />
          </div>
        </div>
        <div className="hero-foot">
          <LockKeyhole aria-hidden="true" />
          One list, just for you
        </div>
      </div>

      <div className="sign-panel">
        <div className="sign-content">
          <p className="eyebrow">Employee access</p>
          <h1 id="screen-heading" ref={headingRef} tabIndex="-1">Sign in</h1>
          <p className="intro">Use your work email and password to open your private task list.</p>

          {previewCredentials ? (
            <aside className="preview-credentials" aria-label="Preview credentials">
              <strong>Preview access</strong>
              <span>Email: {previewCredentials.email}</span>
              <span>Role: {previewCredentials.role}</span>
              <span>Password: {previewCredentials.password}</span>
            </aside>
          ) : null}

          <form className="form-stack" noValidate onSubmit={handleSubmit}>
            {message ? (
              <p id={errorId} className="error" role="alert">{message}</p>
            ) : null}

            <div className="field">
              <label htmlFor="email">Work email</label>
              <input
                ref={emailRef}
                aria-describedby={message ? errorId : undefined}
                aria-invalid={invalidField === 'email'}
                autoComplete="username"
                id="email"
                name="email"
                placeholder="you@example.com"
                type="email"
                value={email}
                onChange={(event) => {
                  setEmail(event.target.value);
                  if (invalidField === 'email') {
                    setInvalidField('');
                  }
                }}
              />
            </div>

            <div className="field">
              <label htmlFor="password">Password</label>
              <input
                ref={passwordRef}
                aria-describedby={message ? errorId : undefined}
                aria-invalid={invalidField === 'password'}
                autoComplete="current-password"
                id="password"
                name="password"
                type="password"
                value={password}
                onChange={(event) => {
                  setPassword(event.target.value);
                  if (invalidField === 'password') {
                    setInvalidField('');
                  }
                }}
              />
            </div>

            <button className="primary action" disabled={busy} type="submit">
              {busy ? 'Signing in...' : 'Sign in'}
              <ArrowRight aria-hidden="true" />
            </button>
          </form>
        </div>
      </div>
    </section>
  );
}
