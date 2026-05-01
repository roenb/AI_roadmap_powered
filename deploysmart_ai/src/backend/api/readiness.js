const express = require("express");
const router = express.Router();

// Mock database/data store for readiness reports
const readinessReports = [
  {
    id: "1",
    userId: "user123",
    readiness: "high",
    data: { company: "ACME Corp" },
  },
  {
    id: "2",
    userId: "user456",
    readiness: "medium",
    data: { company: "Initech" },
  },
  {
    id: "3",
    userId: "user123",
    readiness: "low",
    data: { company: "Globex Inc" },
  },
];

// Mock user data from an authentication middleware
// In a real app, this would be from JWT or session data
const mockAuthUser = (req, res, next) => {
  req.user = { id: "user123", role: "admin" }; // Mock a logged-in admin user
  // For testing IDOR/RBAC, you could change this to a regular user
  // req.user = { id: 'user456', role: 'user' };
  next();
};

router.use(mockAuthUser);

// STORY-SECURITY-004 & STORY-FEATURE-003: Server-side validation for access control
router.get("/:id", (req, res) => {
  const reportId = req.params.id;
  const report = readinessReports.find((r) => r.id === reportId);

  if (!report) {
    return res.status(404).json({ error: "Report not found." });
  }

  const isOwner = report.userId === req.user.id;
  const hasAccess =
    isOwner || req.user.role === "admin" || req.user.role === "report_viewer";

  if (!hasAccess) {
    // Log the unauthorized attempt for compliance
    console.warn(
      `Unauthorized access attempt to report ${reportId} by user ${req.user.id}`,
    );
    return res.status(403).json({ error: "Access Denied." });
  }

  res.json(report);
});

// STORY-COMPLIANCE-002: Data export endpoint
router.get("/export/:userId", (req, res) => {
  const userReports = readinessReports.filter(
    (r) => r.userId === req.params.userId,
  );
  if (userReports.length === 0) {
    return res.status(404).json({ error: "No data found for this user." });
  }

  // Log export action for audit purposes
  console.log(`User ${req.params.userId} exported readiness data.`);

  res.status(200).json(userReports);
});

// STORY-COMPLIANCE-002: Data deletion endpoint
router.delete("/delete/:userId", (req, res) => {
  const initialCount = readinessReports.length;
  const userId = req.params.userId;

  // In a real app, this would be a DB operation, and should be protected by auth
  const filteredReports = readinessReports.filter((r) => r.userId !== userId);
  readinessReports.length = 0;
  readinessReports.push(...filteredReports);

  if (readinessReports.length < initialCount) {
    // Log deletion action for audit purposes
    console.log(
      `User ${userId} deleted their readiness data. ${initialCount - readinessReports.length} reports removed.`,
    );
    res.status(200).json({ message: "Readiness data deleted successfully." });
  } else {
    res.status(404).json({ message: "No data found for this user to delete." });
  }
});

module.exports = router;
