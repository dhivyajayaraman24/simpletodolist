import { useEffect, useState } from 'react';
import { getPreviewLoginCredentials, signIn } from './api.js';

export default function SignIn({ message, setMessage, onSignedIn }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [previewCredentials, setPreviewCredentials] = useState(null);

  useEffect(() => {
    let active = true;

    getPreviewLoginCredentials()
      .then((credentials) => {
        if (active) {
          setPreviewCredentials(credentials);
        }
      })
      .catch(() => {
        if (active) {
          setPreviewCredentials(null);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setMessage('');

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
    <form className="stack" onSubmit={handleSubmit}>
      <div>
        <p className="eyebrow">Welcome back</p>
        <h2>Sign in</h2>
      </div>

      {previewCredentials ? (
        <div className="preview-credentials">
          <strong>Preview access</strong>
          <span>{previewCredentials.email}</span>
          <span>{previewCredentials.role}</span>
          <span>{previewCredentials.password}</span>
        </div>
      ) : null}

      <label>
        <span>Work email</span>
        <input
          autoComplete="email"
          name="email"
          required
          type="email"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
        />
      </label>

      <label>
        <span>Password</span>
        <input
          autoComplete="current-password"
          name="password"
          required
          type="password"
          value={password}
          onChange={(event) => setPassword(event.target.value)}
        />
      </label>

      {message ? <p className="error" role="alert">{message}</p> : null}

      <button className="primary" disabled={busy} type="submit">
        {busy ? 'Signing in...' : 'Sign in'}
      </button>
    </form>
  );
}
