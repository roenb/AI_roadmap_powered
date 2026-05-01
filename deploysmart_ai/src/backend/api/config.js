const express = require("express");
const router = express.Router();

// FIX: Mock DB storage for config data
const configDB = {};

// Mock: req.user would be populated by an auth middleware (e.g., JWT validation)
// For this mock, we assume req.user is available or null.
const requireAdmin = (req, res, next) => {
  // Using a mock user object structure for demonstration
  if (req.user && req.user.role === "admin") {
    next();
  } else {
    // Log unauthorized access attempt (STORY-COMPLIANCE-003)
    console.warn("Unauthorized access attempt to config endpoint:", req.ip);
    res.status(403).json({ error: "Access Denied" });
  }
};

router.post("/save", requireAdmin, async (req, res) => {
  try {
    const configData = req.body;
    // FIX: Save to the mock DB instead of just commenting
    Object.assign(configDB, configData);
    console.log("Saving config to database:", configDB);
    res.status(200).json({ message: "Configuration saved successfully." });
  } catch (error) {
    console.error("Failed to save configuration:", error);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

router.post("/import", requireAdmin, async (req, res) => {
  try {
    const importedConfig = req.body;
    // Add validation logic here before saving
    if (!importedConfig || Object.keys(importedConfig).length === 0) {
      return res
        .status(400)
        .json({ error: "Invalid configuration data provided." });
    }
    console.log("Importing config to database:", importedConfig);
    // Persist the imported configuration to the database
    Object.assign(configDB, importedConfig);
    res.status(200).json({ message: "Configuration imported successfully." });
  } catch (error) {
    console.error("Failed to import configuration:", error);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

module.exports = router;
