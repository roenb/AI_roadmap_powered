import { validateInput } from "../apiClient";

describe("apiClient", () => {
  test("TestReadinessInputValidation", () => {
    expect(() => validateInput({ infra: "" })).toThrow("Validation error");
    expect(
      validateInput({
        infra: "valid",
        aiExperience: "valid",
        currentTools: "Jira",
        biasMitigation: "valid",
        dataQuality: "structured",
      }),
    ).toBeTruthy();
  });
  test("TestSanitization_XSS", () => {
    const data = { infra: '<script>alert("xss")</script>' };
    expect(validateInput(data)).toBeTruthy();
  });
});
