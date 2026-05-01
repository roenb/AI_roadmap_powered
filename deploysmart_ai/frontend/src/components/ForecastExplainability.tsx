export default function ForecastExplainability({ trace }: { trace: any[] }) {
  return (
    <div>
      <h3>Forecast Explainability</h3>
      {trace.map((t, i) => (
        <div key={i}>
          <strong>Step {t.step}</strong>
          <pre>{t.prompt}</pre>
          <pre>{t.response}</pre>
        </div>
      ))}
    </div>
  );
}
