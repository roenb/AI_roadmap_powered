const express = require("express");
const rateLimit = require("express-rate-limit");
const csurf = require("csurf");

const router = express.Router();

const limiter = rateLimit({
  windowMs: 60 * 1000, // 1 minute
  max: 10, // max 10 requests per minute
  message: "Too many requests, please try again after a minute.",
});

// csurf requires session middleware to be placed before it, which is omitted here for simplicity
// but is required for actual token validation.
const csrfProtection = csurf({ cookie: true });

router.post("/", limiter, csrfProtection, (req, res) => {
  // In a real application, this would handle the config save logic.
  // For this example, we will just respond with a success message.
  console.log("CSRF token is valid, and request is not rate-limited.");
  console.log("Received config save request:", req.body);
  res.status(200).json({ message: "Configuration saved successfully." });
});

module.exports = router;
