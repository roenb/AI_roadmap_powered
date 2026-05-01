import React, { useState } from "react";
import {
  Box,
  Button,
  Text,
  VStack,
  HStack,
  useToast,
  useColorModeValue,
} from "@chakra-ui/react";
import { useTranslation } from "react-i18next";
import { apiClient } from "../utils/apiClient"; // Assuming apiClient for submission

// Utility to check if a week has passed (7 days in milliseconds)
const ONE_WEEK_MS = 7 * 24 * 60 * 60 * 1000;

// Mock mapping for simplicity, in a real system this would be backend-driven
const surveyQuestions = {
  automation_exposure: {
    textKey: "How much of your role is already being affected by AI tools?",
    options: [
      { label: "Not at all (0%)", value: 0 },
      { label: "Minor usage (10-30%)", value: 0.2 },
      { label: "Substantial reliance (40-60%)", value: 0.5 },
      { label: "Mission Critical (70%+)", value: 0.8 },
    ],
  },
  readiness_perception: {
    textKey: "Are you proactively upskilling or waiting to see what happens?",
    options: [
      { label: "I'm waiting (High Risk)", value: 0.1 },
      { label: "Planning soon (Medium Risk)", value: 0.4 },
      { label: "Actively training (Low Risk)", value: 0.9 },
    ],
  },
};

export const InlineSurvey = ({
  metricKey,
  sessionId,
  occupationCode,
  userState,
}) => {
  const { t } = useTranslation("forecast");
  const toast = useToast();
  const [isSubmitted, setIsSubmitted] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const question =
    surveyQuestions[metricKey] || surveyQuestions.automation_exposure;

  // Check local storage for time lock
  const lastSubmitTimeKey = `survey_lock_${metricKey}_${sessionId}`;
  const lastSubmitTime = localStorage.getItem(lastSubmitTimeKey);
  const canSubmit =
    !lastSubmitTime || Date.now() - parseInt(lastSubmitTime) > ONE_WEEK_MS;

  const handleSubmit = async (value) => {
    if (!canSubmit) {
      toast({
        title: "Submission Locked",
        description:
          "You can only submit a survey response once per week to ensure data quality.",
        status: "warning",
        duration: 5000,
        isClosable: true,
      });
      return;
    }

    setIsLoading(true);
    try {
      // CRITICAL LOGIC: Send the survey response to the new API endpoint
      // This POST needs to exist in the backend (e.g., in routers/survey.py)
      await apiClient.post("/api/survey/submit", {
        session_id: sessionId,
        occupation_code: occupationCode,
        metric_key: metricKey,
        numeric_value: value,
        user_state: userState,
        period: "weekly",
      });

      // On successful submission, apply the local time lock
      localStorage.setItem(lastSubmitTimeKey, Date.now().toString());
      setIsSubmitted(true);

      toast({
        title: "Signal Received.",
        description:
          "Your signal has been incorporated into the global confidence score.",
        status: "success",
        duration: 3000,
        isClosable: true,
      });
    } catch (error) {
      console.error("Survey submission error:", error);
      toast({
        title: "Submission Failed",
        description: "Could not submit your response. Please try again.",
        status: "error",
        duration: 5000,
        isClosable: true,
      });
    } finally {
      setIsLoading(false);
    }
  };

  if (isSubmitted || !canSubmit) {
    return (
      <Box
        p={4}
        bg={useColorModeValue("gray.800", "gray.800")}
        borderRadius="md"
        mt={4}
        textAlign="center"
      >
        <Text fontWeight="bold" color="green.400">
          {isSubmitted ? "SIGNAL INCORPORATED." : "VIEW LOCKED."}
        </Text>
        <Text fontSize="sm" color="gray.400">
          {isSubmitted
            ? "Thank you for your input. Your data helps stabilize the forecast."
            : "You have already contributed this week. Come back soon for the next phase of the forecast."}
        </Text>
      </Box>
    );
  }

  return (
    <VStack
      p={6}
      bg={useColorModeValue("rgba(255,255,255,0.05)", "rgba(255,255,255,0.05)")}
      borderRadius="lg"
      align="start"
      spacing={4}
      w="100%"
      mt={8}
    >
      <Text fontWeight="bold" fontSize="lg">
        [Survey] {question.textKey}
      </Text>
      <HStack spacing={4} wrap="wrap">
        {question.options.map((option) => (
          <Button
            key={option.value}
            isLoading={isLoading}
            onClick={() => handleSubmit(option.value)}
            colorScheme="purple"
            variant="outline"
            size="sm"
          >
            {option.label}
          </Button>
        ))}
      </HStack>
    </VStack>
  );
};
