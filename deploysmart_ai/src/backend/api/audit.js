const express = require("express");
const router = express.Router();

// FIX: Mock persistent log storage
const auditLogs = [];

router.post("/", (req, res) => {
  try {
    const { action, user, timestamp, details } = req.body;
    if (!action || !user || !timestamp) {
      return res
        .status(400)
        .json({ error: "Missing required audit log fields." });
    }
    const newLog = { action, user, timestamp, details };
    auditLogs.push(newLog);
    console.log("New audit log entry recorded:", newLog);
    // FIX: The logging endpoint simply records to the array, demonstrating functionality
    res.status(200).json({ message: "Audit log recorded successfully." });
  } catch (error) {
    console.error("Failed to process audit log:", error);
    res.status(500).json({ error: "Internal Server Error" });
  }
});

module.exports = router;
