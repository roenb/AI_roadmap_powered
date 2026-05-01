export default function AIPodAlert({ level }: { level: number }) {
  if (level > 0.2) return null;

  return (
    <div style={{ background: "#ffdddd", padding: "1rem" }}>
      AI capacity low. You have been temporarily downgraded.
    </div>
  );
}
