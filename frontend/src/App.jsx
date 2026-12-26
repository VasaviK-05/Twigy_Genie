import React, { useEffect, useRef, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const CITIES = [
  "Hyderabad", "Bengaluru", "Mumbai",
  "Delhi", "Chennai", "Pune"
];

const ALLERGENS = [
  "dairy", "gluten", "soy", "peanut",
  "tree_nut", "egg", "shellfish"
];

const SUGGESTIONS = [
  "Find spicy food under ₹300",
  "Suggest a vegetarian dinner",
  "Find food arriving within 30 minutes",
  "Show my cart"
];

async function api(path, token, method = "GET", body) {
  const headers = {
    "Content-Type": "application/json"
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`/api${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body)
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const detail = data.detail;

    const message = Array.isArray(detail)
      ? detail.map(item => item.msg).join(". ")
      : typeof detail === "string"
        ? detail
        : `Request failed (${response.status})`;

    throw new Error(message);
  }

  return data;
}

function Brand() {
  return (
    <div className="brand">
      <div className="brand-icon">✳</div>
      <div>
        <strong>Twiggy<span>Genie</span></strong>
        <small>AI food assistant</small>
      </div>
    </div>
  );
}

function AuthScreen({ onLogin }) {
  const [register, setRegister] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    city: "Hyderabad",
    diet: "veg",
    allergens: [],
    address: "",
    budget: ""
  });

  function update(key, value) {
    setForm(previous => ({
      ...previous,
      [key]: value
    }));
  }

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");

    try {
      const body = register
        ? {
            ...form,
            budget: form.budget ? Number(form.budget) : null
          }
        : {
            email: form.email,
            password: form.password
          };

      const data = await api(
        register ? "/auth/register" : "/auth/login",
        null,
        "POST",
        body
      );

      onLogin(data.token);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-layout">

      <section className="auth-intro">
        <Brand />

        <div>
          <p className="eyebrow">FOOD, MADE PERSONAL</p>
          <h1>Good food.<br />Less searching.</h1>
          <p>
            Discover meals, manage your cart and order
            through an intelligent assistant that respects
            your preferences.
          </p>
        </div>

        <div className="auth-benefits">
          <p>✳ Personalised recommendations</p>
          <p>✳ Dietary and allergen safeguards</p>
          <p>✳ Orders confirmed only by you</p>
        </div>
      </section>

      <section className="auth-main">
        <form className="auth-form" onSubmit={submit}>
          <h2>{register ? "Create your account" : "Welcome back"}</h2>

          <p className="muted">
            {register
              ? "Tell Genie a little about yourself."
              : "Sign in to your personal food assistant."}
          </p>

          {register && (
            <label>
              Name
              <input
                required
                value={form.name}
                onChange={e => update("name", e.target.value)}
              />
            </label>
          )}

          <label>
            Email
            <input
              required
              type="email"
              value={form.email}
              onChange={e => update("email", e.target.value)}
            />
          </label>

          <label>
            Password
            <input
              required
              type="password"
              minLength={register ? 8 : 1}
              value={form.password}
              onChange={e => update("password", e.target.value)}
            />
          </label>

          {register && (
            <>
              <div className="form-row">
                <label>
                  City
                  <select
                    value={form.city}
                    onChange={e => update("city", e.target.value)}
                  >
                    {CITIES.map(city => (
                      <option key={city}>{city}</option>
                    ))}
                  </select>
                </label>

                <label>
                  Dietary preference
                  <select
                    value={form.diet}
                    onChange={e => update("diet", e.target.value)}
                  >
                    <option value="veg">Vegetarian</option>
                    <option value="nonveg">Non-vegetarian</option>
                    <option value="jain">Jain</option>
                    <option value="eggetarian">Eggetarian</option>
                  </select>
                </label>
              </div>

              <label>
                Delivery address
                <input
                  required
                  value={form.address}
                  onChange={e => update("address", e.target.value)}
                />
              </label>

              <label>
                Preferred budget (₹)
                <input
                  type="number"
                  min="1"
                  placeholder="Optional"
                  value={form.budget}
                  onChange={e => update("budget", e.target.value)}
                />
              </label>

              <fieldset>
                <legend>Allergens to avoid</legend>

                <div className="allergen-grid">
                  {ALLERGENS.map(allergen => (
                    <label className="check-label" key={allergen}>
                      <input
                        type="checkbox"
                        checked={form.allergens.includes(allergen)}
                        onChange={e => update(
                          "allergens",
                          e.target.checked
                            ? [...form.allergens, allergen]
                            : form.allergens.filter(a => a !== allergen)
                        )}
                      />

                      {allergen.replaceAll("_", " ")}
                    </label>
                  ))}
                </div>
              </fieldset>
            </>
          )}

          {error && <div className="error">{error}</div>}

          <button className="primary" disabled={busy}>
            {busy
              ? "Please wait..."
              : register ? "Create account" : "Sign in"}
          </button>

          <button
            type="button"
            className="text-button"
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register
              ? "Already have an account? Sign in"
              : "New to Twiggy Genie? Create an account"}
          </button>
        </form>
      </section>
    </div>
  );
}

function App() {
  const [token, setToken] = useState(
    () => sessionStorage.getItem("twiggy_token")
  );

  const [profile, setProfile] = useState(null);
  const [cart, setCart] = useState(null);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [preview, setPreview] = useState(null);
  const [stage, setStage] = useState(null);
  const [budgetApproved, setBudgetApproved] = useState(false);
  const [order, setOrder] = useState(null);

  const endRef = useRef(null);

  function login(value) {
    sessionStorage.setItem("twiggy_token", value);
    setToken(value);
  }

  function logout() {
    sessionStorage.removeItem("twiggy_token");
    setToken(null);
    setProfile(null);
    setCart(null);
    setMessages([]);
    setPreview(null);
    setStage(null);
    setBudgetApproved(false);
    setOrder(null);
    setError("");
  }

  async function refreshCart() {
    const data = await api("/cart", token);
    setCart(data);
  }

  useEffect(() => {
    if (!token) return;

    let active = true;

    Promise.all([
      api("/profile", token),
      api("/cart", token)
    ])
      .then(([user, currentCart]) => {
        if (active) {
          setProfile(user);
          setCart(currentCart);
        }
      })
      .catch(() => {
        if (active) logout();
      });

    return () => {
      active = false;
    };
  }, [token]);

  useEffect(() => {
    endRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end"
    });
  }, [messages, preview, busy]);

  function applyResult(data) {
    setMessages(previous => [
      ...previous,
      {
        role: "assistant",
        content: data.reply,
        trace: data.tool_trace,
        usage: data.usage,
        latency: data.latency_ms
      }
    ]);

    setPreview(data.preview);
    setStage(data.confirmation_stage);
    setBudgetApproved(false);

    if (data.order) {
      setOrder(data.order);
    }
  }

  async function send(text) {
    const message = text.trim();

    if (!message || busy) return;

    setInput("");
    setBusy(true);
    setError("");

    setMessages(previous => [
      ...previous,
      { role: "user", content: message }
    ]);

    try {
      const data = await api(
        "/genie/chat",
        token,
        "POST",
        { message }
      );

      applyResult(data);
      await refreshCart();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmOrder() {
    if (!preview || busy) return;

    setBusy(true);
    setError("");

    try {
      const data = await api(
        "/genie/confirm",
        token,
        "POST",
        {
          confirmation_id: preview.confirmation_id,
          confirmed: true,
          approve_over_budget: budgetApproved,
          second_confirmation: stage === "second"
        }
      );

      applyResult(data);
      await refreshCart();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function trackOrder() {
    if (!order || busy) return;

    setBusy(true);
    setError("");

    try {
      const data = await api(
        `/orders/${order.order_id}`,
        token
      );

      setOrder(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  async function cancelOrder() {
    if (!order || busy) return;

    if (!window.confirm("Cancel this simulated order?")) {
      return;
    }

    setBusy(true);
    setError("");

    try {
      const data = await api(
        `/orders/${order.order_id}/cancel`,
        token,
        "POST"
      );

      setOrder(data);

      setMessages(previous => [
        ...previous,
        {
          role: "assistant",
          content: `Order status: **${data.status}**`
        }
      ]);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  if (!token) {
    return <AuthScreen onLogin={login} />;
  }

  if (!profile) {
    return <div className="loading">Loading Twiggy Genie…</div>;
  }

  const items = cart?.items || [];

  return (
    <div className="app-layout">

      <aside className="sidebar">
        <Brand />

        <div className="profile">
          <p className="eyebrow">YOUR PROFILE</p>
          <h3>{profile.name}</h3>
          <p>{profile.city}</p>

          <span className="pill">{profile.diet}</span>

          <div className="profile-detail">
            <small>Preferred budget</small>
            <strong>
              {profile.budget ? `₹${profile.budget}` : "Not set"}
            </strong>
          </div>

          <div className="profile-detail">
            <small>Avoiding</small>
            <strong>
              {profile.allergens?.join(", ") || "None"}
            </strong>
          </div>

          {profile.location_is_estimated && (
            <small className="muted">
              Delivery estimates use your city location.
            </small>
          )}
        </div>

        <div className="suggestions">
          <p className="eyebrow">TRY ASKING</p>

          {SUGGESTIONS.map(text => (
            <button
              key={text}
              disabled={busy}
              onClick={() => send(text)}
            >
              {text}
              <span>↗</span>
            </button>
          ))}
        </div>

        <button
          className="secondary logout"
          disabled={busy}
          onClick={logout}
        >
          Sign out
        </button>
      </aside>

      <main className="chat-panel">

        <header className="chat-header">
          <div>
            <h2>Genie Assistant</h2>
            <p>Discover, decide and order.</p>
          </div>
          <span className="pill">MCP-powered</span>
        </header>

        <div className="conversation">

          {messages.length === 0 && (
            <div className="welcome">
              <div className="welcome-icon">✳</div>
              <h1>What's on your mind,<br />{profile.name}?</h1>
              <p>Tell Genie what you're craving today.</p>

              <div className="welcome-suggestions">
                {SUGGESTIONS.slice(0, 3).map(text => (
                  <button
                    key={text}
                    className="secondary"
                    onClick={() => send(text)}
                  >
                    {text}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`message ${message.role}`}
            >
              <div className="message-label">
                {message.role === "assistant" ? "✳ Genie" : "You"}
              </div>

              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                skipHtml
                components={{
                  a: ({ children }) => <span>{children}</span>,
                  img: () => null
                }}
              >
                {message.content}
              </ReactMarkdown>

              {message.trace?.length > 0 && (
                <details className="trace">
                  <summary>
                    {message.trace.length} tool calls ·{" "}
                    {message.latency
                      ? `${(message.latency / 1000).toFixed(2)}s`
                      : "Completed"}
                  </summary>

                  {message.trace.map((call, i) => (
                    <div key={i}>
                      {call.ok ? "✓" : "✕"} {call.tool}
                    </div>
                  ))}

                  <small>
                    Tokens: {message.usage?.total_tokens || 0}
                  </small>
                </details>
              )}
            </div>
          ))}

          {preview && (
            <section className="preview-card">
              <div className="eyebrow">REVIEW YOUR ORDER</div>
              <h3>{preview.restaurant_name}</h3>

              {preview.items?.map(item => (
                <div className="item-row" key={item.dish_id}>
                  <span>{item.name} × {item.quantity}</span>
                  <strong>₹{item.line_total}</strong>
                </div>
              ))}

              <div className="total-row">
                <span>Total</span>
                <strong>₹{preview.total}</strong>
              </div>

              <p>Estimated delivery: {preview.eta_minutes} min</p>
              <p>Address: {preview.delivery_address}</p>

              {preview.requires_budget_approval && (
                <label className="check-label warning">
                  <input
                    type="checkbox"
                    checked={budgetApproved}
                    onChange={e =>
                      setBudgetApproved(e.target.checked)
                    }
                  />
                  I approve exceeding my preferred budget.
                </label>
              )}

              {stage === "second" && (
                <p className="warning">
                  High-value order. Please confirm a second time.
                </p>
              )}

              <button
                className="primary"
                disabled={
                  busy ||
                  (preview.requires_budget_approval && !budgetApproved)
                }
                onClick={confirmOrder}
              >
                {stage === "second"
                  ? "Confirm high-value order"
                  : `Confirm order · ₹${preview.total}`}
              </button>
            </section>
          )}

          {busy && <p className="thinking">✳ Genie is working…</p>}

          <div ref={endRef} />
        </div>

        <div className="composer-area">
          {error && <div className="error">{error}</div>}

          <form
            className="composer"
            onSubmit={e => {
              e.preventDefault();
              send(input);
            }}
          >
            <input
              placeholder="Ask Genie anything about food..."
              value={input}
              maxLength={2000}
              onChange={e => setInput(e.target.value)}
              disabled={busy}
            />

            <button
              className="primary send"
              disabled={busy || !input.trim()}
            >
              ↑
            </button>
          </form>

          <small>
            Simulated food ordering. No real payments or deliveries.
          </small>
        </div>
      </main>

      <aside className="cart-panel">

        <h2>Your cart</h2>
        <p className="muted">
          {items.reduce((total, item) => total + item.quantity, 0)} items
        </p>

        {items.length === 0 && (
          <div className="empty-cart">
            <span>🛍</span>
            <p>Your cart is empty.</p>
            <small>Ask Genie to find something delicious.</small>
          </div>
        )}

        {items.map(item => (
          <div className="cart-item" key={item.dish_id}>
            <strong>{item.name}</strong>

            <div className="item-row">
              <small>Qty: {item.quantity}</small>
              <span>₹{item.line_total}</span>
            </div>
          </div>
        ))}

        <div className="total-row">
          <span>Subtotal</span>
          <strong>₹{cart?.total || 0}</strong>
        </div>

        {cart?.hard_budget != null && (
          <p className="muted">
            Spending limit: ₹{cart.hard_budget}
          </p>
        )}

        <button
          className="primary"
          disabled={busy || items.length === 0 || !!preview}
          onClick={() =>
            send("Generate an order preview for my existing cart.")
          }
        >
          Review checkout
        </button>

        <button
          className="secondary"
          disabled={busy || items.length === 0}
          onClick={() => send("Clear my cart.")}
        >
          Clear cart
        </button>

        {order && (
          <section className="order-card">
            <p className="eyebrow">LATEST ORDER</p>
            <h3>₹{order.total_price}</h3>
            <span className="pill">
              {order.status.replaceAll("_", " ")}
            </span>

            <small className="order-id">{order.order_id}</small>

            <p>ETA: {order.eta_minutes} min</p>

            <button
              className="secondary"
              disabled={busy}
              onClick={trackOrder}
            >
              Refresh order status
            </button>

            <button
              className="secondary"
              disabled={
                busy ||
                !["PLACED", "ACCEPTED", "PREPARING"].includes(order.status)
              }
              onClick={cancelOrder}
            >
              Cancel order
            </button>
          </section>
        )}

        <div className="safety-note">
          <strong>You're in control.</strong>
          <p>
            Genie prepares your order. Only you can confirm it
            through the app.
          </p>
        </div>

      </aside>
    </div>
  );
}

export default App;