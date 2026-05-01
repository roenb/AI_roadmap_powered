import React, { useState, useEffect } from "react";
import {
  Box,
  Button,
  Heading,
  VStack,
  RadioGroup,
  Radio,
  Select,
  CheckboxGroup,
  Checkbox,
  Stack,
  Text,
} from "@chakra-ui/react";

const CATEGORIES = [
  "Software Development",
  "Cybersecurity",
  "Marketing",
  "Sales",
  "HR",
  "Operations",
  "Finance",
  "Customer Support",
  "Strategy",
];

const INDUSTRIES = [
  "Healthcare",
  "Finance",
  "Retail",
  "Manufacturing",
  "Education",
  "Technology",
];

export default function ReadinessWizard({ onSubmit }) {
  const [step, setStep] = useState(0);
  const [companySize, setCompanySize] = useState("");
  const [industry, setIndustry] = useState("");
  const [focusAreas, setFocusAreas] = useState([]);

  useEffect(() => {
    const cached = localStorage.getItem("readiness_state");
    if (cached) {
      const parsed = JSON.parse(cached);
      setCompanySize(parsed.companySize || "");
      setIndustry(parsed.industry || "");
      setFocusAreas(parsed.focusAreas || []);
    }
  }, []);

  useEffect(() => {
    localStorage.setItem(
      "readiness_state",
      JSON.stringify({ companySize, industry, focusAreas }),
    );
  }, [companySize, industry, focusAreas]);

  const handleNext = () => setStep((s) => s + 1);
  const handleBack = () => setStep((s) => s - 1);
  const handleSubmit = () => onSubmit({ companySize, industry, focusAreas });

  return (
    <Box p={6} shadow="md" borderWidth="1px" borderRadius="md">
      <Heading size="md" mb={4}>
        Step {step + 1}
      </Heading>
      {step === 0 && (
        <RadioGroup onChange={setCompanySize} value={companySize}>
          <Stack direction="column">
            <Radio value="Startup">Startup</Radio>
            <Radio value="SME">SME</Radio>
            <Radio value="Enterprise">Enterprise</Radio>
          </Stack>
        </RadioGroup>
      )}
      {step === 1 && (
        <Select
          placeholder="Select your industry"
          value={industry}
          onChange={(e) => setIndustry(e.target.value)}
        >
          {INDUSTRIES.map((ind) => (
            <option key={ind} value={ind}>
              {ind}
            </option>
          ))}
        </Select>
      )}
      {step === 2 && (
        <CheckboxGroup value={focusAreas} onChange={setFocusAreas}>
          <Stack direction="column">
            {CATEGORIES.map((cat) => (
              <Checkbox key={cat} value={cat}>
                {cat}
              </Checkbox>
            ))}
          </Stack>
        </CheckboxGroup>
      )}
      <VStack mt={6} spacing={4}>
        {step > 0 && <Button onClick={handleBack}>Back</Button>}
        {step < 2 && (
          <Button colorScheme="teal" onClick={handleNext}>
            Next
          </Button>
        )}
        {step === 2 && (
          <Button colorScheme="blue" onClick={handleSubmit}>
            Submit
          </Button>
        )}
      </VStack>
    </Box>
  );
}
