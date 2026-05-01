import React, { useState, useCallback, useMemo } from "react";
import {
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalBody,
  ModalCloseButton,
  Button,
  VStack,
  Text,
  Select,
  Heading,
  useColorModeValue,
  useToast,
  Icon,
  Box,
  Progress,
  HStack,
} from "@chakra-ui/react";
import {
  FaUserCheck,
  FaLayerGroup,
  FaShieldAlt,
  FaChartBar,
  FaArrowRight,
} from "react-icons/fa";
import { useTranslation } from "react-i18next";

// Simplified survey questions focused on personal AI readiness factors
const SURVEY_QUESTIONS = [
  {
    id: "dataLiteracy",
    labelKey: "survey.q1",
    icon: FaChartBar,
    optionsKey: "options.q1",
    default: 0.5,
  },
  {
    id: "techAdaptability",
    labelKey: "survey.q2",
    icon: FaLayerGroup,
    optionsKey: "options.q2",
    default: 0.5,
  },
  {
    id: "roleAutomationRisk",
    labelKey: "survey.q3",
    icon: FaShieldAlt,
    optionsKey: "options.q3",
    default: 0.5,
  },
  {
    id: "upskillingInvestment",
    labelKey: "survey.q4",
    icon: FaUserCheck,
    optionsKey: "options.q4",
    default: 0.5,
  },
];

const calculatePersonalRiskAdjustment = (results) => {
  // Scoring Logic: (High Data Literacy / High Adaptability) LOWERS risk.
  // (High Automation Risk / Low Investment) INCREASES risk.

  const dataLiteracyFactor = results.dataLiteracy; // 0 (Low) to 1 (High)
  const techAdaptabilityFactor = results.techAdaptability;
  const roleAutomationRiskFactor = results.roleAutomationRisk;
  const upskillingInvestmentFactor = results.upskillingInvestment;

  // Weighting:
  // Personal mitigation (Literacy, Adaptability) reduce displacement (negative modifier)
  const mitigationScore =
    dataLiteracyFactor * 0.3 + techAdaptabilityFactor * 0.2;

  // External risks (Automation Risk) and lack of mitigation (low Upskilling) increase displacement (positive modifier)
  const riskScore =
    roleAutomationRiskFactor * 0.3 + (1.0 - upskillingInvestmentFactor) * 0.2; // Note: Invert upskilling for risk

  // Net adjustment factor (-10% to +10% adjustment on initial displacement forecast)
  // The factor will range from roughly: (0.3*0.2 + 0.8*0.2) = 0.22 (max mitigation) to (0.8*0.3 + 0.8*0.2) = 0.4 (max risk)
  // The simplified adjustment logic from Patch 4 is retained: max range ~ +/- 10
  const netAdjustment = (riskScore - mitigationScore) * 20;

  return Math.round(netAdjustment * 10) / 10; // return to 1 decimal place
};

const GvsReadinessSurvey = ({ isOpen, onClose, onComplete }) => {
  const { t } = useTranslation(["readiness", "login"]);
  const toast = useToast();
  const headerBg = useColorModeValue("brand.500", "brand.600");
  const [currentStep, setCurrentStep] = useState(0);
  const [answers, setAnswers] = useState(() => {
    // Initialize answers with default values (mid-point)
    return SURVEY_QUESTIONS.reduce((acc, q) => {
      acc[q.id] = q.default;
      return acc;
    }, {});
  });

  const currentQuestion = SURVEY_QUESTIONS[currentStep];
  const progress = ((currentStep + 1) / SURVEY_QUESTIONS.length) * 100;

  const handleAnswerChange = (e) => {
    // Store value as a float (0.25, 0.5, 0.75, 1.0) based on option value
    const value = parseFloat(e.target.value);
    setAnswers((prev) => ({ ...prev, [currentQuestion.id]: value }));
  };

  const handleNext = () => {
    // Simple validation: ensure an option is selected (or default is used)
    if (currentStep < SURVEY_QUESTIONS.length - 1) {
      setCurrentStep((prev) => prev + 1);
    } else {
      // End of survey: Calculate result and call onComplete
      const adjustment = calculatePersonalRiskAdjustment(answers);
      toast({
        title: t("survey.completeTitle", { ns: "readiness" }),
        description: t("survey.completeDesc", {
          adjustment: Math.abs(adjustment).toFixed(1),
        }),
        status: "success",
        isClosable: true,
      });
      onComplete({ adjustment, answers });
      onClose();
    }
  };

  const handleClose = useCallback(() => {
    // If user closes, return the partial result (or default) so the view can update
    const adjustment = calculatePersonalRiskAdjustment(answers);
    onComplete({ adjustment, answers });
    onClose();
  }, [answers, onComplete, onClose]);

  // CRITICAL: Ensure correct option array is loaded and falls back safely
  const options = useMemo(() => {
    if (!currentQuestion) return [];
    return (
      t(currentQuestion.optionsKey, { returnObjects: true, ns: "readiness" }) ||
      []
    );
  }, [t, currentQuestion]);

  return (
    <Modal isOpen={isOpen} onClose={handleClose} isCentered size="xl">
      <ModalOverlay bg="rgba(0, 0, 0, 0.8)" />
      <ModalContent
        bg={useColorModeValue("white", "gray.800")}
        color="white"
        borderRadius="xl"
        overflow="hidden"
      >
        <ModalHeader bg={headerBg} color="white" py={4}>
          <HStack spacing={3} alignItems="center">
            <Icon as={currentQuestion?.icon} boxSize={6} />
            <Heading size="md">
              {t("survey.title", { ns: "readiness" })}
            </Heading>
          </HStack>
          {/* Use currentStep + 1 in the label for user experience */}
          <Text fontSize="xs" color="whiteAlpha.700" mt={1}>
            {t("survey.step", {
              ns: "readiness",
              current: currentStep + 1,
              total: SURVEY_QUESTIONS.length,
            })}
          </Text>
          <Progress
            value={progress}
            size="xs"
            colorScheme="cyan"
            mt={2}
            borderRadius="full"
          />
        </ModalHeader>
        <ModalCloseButton color="white" _hover={{ bg: "whiteAlpha.300" }} />

        <ModalBody p={6}>
          <VStack spacing={6} align="stretch">
            <Box>
              <Text
                fontSize="lg"
                fontWeight="semibold"
                color={useColorModeValue("gray.800", "whiteAlpha.900")}
              >
                {currentStep + 1}.{" "}
                {t(currentQuestion?.labelKey, { ns: "readiness" })}
              </Text>
              <Text
                fontSize="sm"
                color={useColorModeValue("gray.600", "gray.400")}
              >
                {t("survey.prompt", { ns: "readiness" })}
              </Text>
            </Box>

            <Select
              placeholder={t("survey.selectPlaceholder", { ns: "readiness" })}
              value={answers[currentQuestion?.id] || currentQuestion?.default}
              onChange={handleAnswerChange}
              size="lg"
              color={useColorModeValue("gray.800", "white")}
              bg={useColorModeValue("gray.100", "gray.700")}
            >
              {/* Render options from i18n file */}
              {options.map((opt, index) => (
                <option
                  key={index}
                  value={opt.value}
                  className={useColorModeValue("bg-white", "bg-gray-700")}
                  style={{ color: useColorModeValue("black", "white") }}
                >
                  {opt.label}
                </option>
              ))}
            </Select>

            <Button
              colorScheme="cyan"
              size="lg"
              onClick={handleNext}
              rightIcon={<Icon as={FaArrowRight} />}
              isDisabled={!answers[currentQuestion?.id]}
            >
              {currentStep < SURVEY_QUESTIONS.length - 1
                ? t("survey.nextButton", { ns: "readiness" })
                : t("survey.finishButton", { ns: "readiness" })}
            </Button>
          </VStack>
        </ModalBody>
      </ModalContent>
    </Modal>
  );
};

export default GvsReadinessSurvey;
