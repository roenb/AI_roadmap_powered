"use client";
// deploysmart_ai_web_src/frontend/src/components/ProgressDisplay.tsx
import React from "react";
import {
  Box,
  Text,
  VStack,
  HStack,
  Icon,
  Collapse,
  useDisclosure,
  Code,
  Divider,
  Tag,
  TagLabel,
  Heading,
  useColorModeValue,
  Progress,
  Button,
  List,
  ListItem,
} from "@chakra-ui/react";
import {
  MdCheckCircle,
  MdError,
  MdInfoOutline,
  MdExpandLess,
  MdExpandMore,
} from "react-icons/md";
import {
  FaLightbulb,
  FaExclamationTriangle,
  FaShieldAlt,
  FaChartLine,
  FaCheckCircle,
} from "react-icons/fa";

// FIX: Ensure ProgressDetailType is defined here matching expectations
type ProgressDetailType = "error" | "success" | "info" | "warning";

interface ProgressDetail {
  step: string;
  data: any;
  type: ProgressDetailType; // Use the specific type here
}

interface ProgressDisplayProps {
  currentMessage: string | null;
  currentStep: number;
  totalSteps: number;
  progressDetails: ProgressDetail[];
  hasError: boolean;
}

const getStatusIcon = (type: string) => {
  switch (type) {
    case "success":
      return <Icon as={MdCheckCircle} color="green.500" />;
    case "error":
      return <Icon as={MdError} color="red.500" />;
    case "warning":
      return <Icon as={FaExclamationTriangle} color="orange.500" />;
    case "info":
    default:
      return <Icon as={MdInfoOutline} color="blue.500" />;
  }
};

const ProgressDisplay: React.FC<ProgressDisplayProps> = ({
  currentMessage,
  currentStep,
  totalSteps,
  progressDetails,
  hasError,
}) => {
  const { isOpen: isDetailsOpen, onToggle: toggleDetails } = useDisclosure();
  const cardBg = useColorModeValue("white", "gray.700");
  const detailBg = useColorModeValue("gray.50", "gray.800");
  const borderColor = useColorModeValue("gray.200", "gray.600");
  const textColor = useColorModeValue("gray.700", "gray.200");
  const successColor = useColorModeValue("green.600", "green.300");
  const errorColor = useColorModeValue("red.600", "red.300");
  const infoColor = useColorModeValue("blue.600", "blue.300");
  const warningColor = useColorModeValue("orange.600", "orange.300");

  const getTagColorScheme = (type: string) => {
    switch (type) {
      case "success":
        return "green";
      case "error":
        return "red";
      case "warning":
        return "orange";
      case "info":
      default:
        return "blue";
    }
  };

  const renderSection = (
    title: string,
    items: string[] | undefined,
    icon: React.ElementType,
    color: string,
  ) => {
    if (!items || items.length === 0) return null;

    return (
      <Box
        mt={4}
        p={3}
        borderWidth="1px"
        borderRadius="md"
        bg={detailBg}
        borderColor={borderColor}
      >
        <HStack mb={1}>
          <Icon as={icon} color={color} />
          <Text fontWeight="semibold" fontSize="sm" color={textColor}>
            {title}:
          </Text>
        </HStack>
        <List spacing={0.5} ml={2}>
          {items.map((item, i) => (
            <ListItem key={i} fontSize="xs" color={textColor}>
              • {item}
            </ListItem>
          ))}
        </List>
      </Box>
    );
  };

  const renderScores = (scores: any) => {
    if (
      !scores ||
      typeof scores !== "object" ||
      Object.keys(scores).length === 0
    )
      return null;
    return (
      <Box
        mt={4}
        p={3}
        borderWidth="1px"
        borderRadius="md"
        bg={detailBg}
        borderColor={borderColor}
      >
        <HStack mb={2}>
          <Icon as={FaChartLine} color={infoColor} />
          <Text fontWeight="semibold" fontSize="sm" color={textColor}>
            Category Scores:
          </Text>
        </HStack>
        <List spacing={0.5} ml={2}>
          {Object.entries(scores).map(([key, value]) => (
            <ListItem key={key} fontSize="xs" color={textColor}>
              <Text as="span" fontWeight="bold" textTransform="capitalize">
                {key}:
              </Text>{" "}
              {value as string | number}
            </ListItem>
          ))}
        </List>
      </Box>
    );
  };

  return (
    <VStack
      spacing={4}
      align="stretch"
      padding="4"
      borderWidth="1px"
      borderRadius="lg"
      boxShadow="md"
      bg={cardBg}
    >
      <HStack justifyContent="space-between" alignItems="center">
        <HStack>
          <Icon
            as={hasError ? MdError : MdInfoOutline}
            color={hasError ? errorColor : infoColor}
            boxSize={6}
          />
          <Text
            fontSize="xl"
            fontWeight="bold"
            color={hasError ? errorColor : textColor}
          >
            {currentMessage || "Processing..."}
          </Text>
        </HStack>
        {totalSteps > 0 && currentStep <= totalSteps && (
          <Text fontSize="md" color={textColor}>
            Step {currentStep} of {totalSteps}
          </Text>
        )}
      </HStack>

      {/* Progress Bar */}

      {totalSteps > 0 && (
        <VStack align="stretch" w="100%">
          <Text fontSize="sm" color={textColor}>
            Overall Progress:{" "}
            {totalSteps > 0 ? ((currentStep / totalSteps) * 100).toFixed(0) : 0}
            %
          </Text>
          <Box w="100%">
            <Progress
              value={totalSteps > 0 ? (currentStep / totalSteps) * 100 : 0}
              max={100}
              size="sm"
              colorScheme={hasError ? "red" : "blue"}
              hasStripe
              isAnimated={!hasError && currentStep < totalSteps}
            />
          </Box>
        </VStack>
      )}

      {/* Toggle Button for Details */}

      {progressDetails.length > 0 && (
        <HStack justifyContent="flex-end" w="100%">
          <Button
            onClick={toggleDetails}
            size="sm"
            variant="ghost"
            rightIcon={isDetailsOpen ? <MdExpandLess /> : <MdExpandMore />}
            colorScheme="blue"
          >
            {isDetailsOpen ? "Hide Details" : "Show Details"}
          </Button>
        </HStack>
      )}

      {/* Collapsible Details Panel */}
      <Collapse in={isDetailsOpen} animateOpacity>
        <VStack
          align="stretch"
          spacing={3}
          p={3}
          borderWidth="1px"
          borderRadius="lg"
          bg={detailBg}
          borderColor={borderColor}
        >
          <Heading size="sm" color={textColor}>
            Analysis Breakdown:
          </Heading>

          {progressDetails.map((detail, index) => (
            <Box
              key={index}
              p={3}
              borderWidth="1px"
              borderRadius="md"
              bg={cardBg}
              borderColor={borderColor}
              boxShadow="xs"
            >
              <HStack>
                {getStatusIcon(detail.type)}

                <Text fontWeight="semibold" color={textColor}>
                  {detail.step}
                  <Tag
                    size="sm"
                    ml={2}
                    colorScheme={getTagColorScheme(detail.type)}
                  >
                    <TagLabel>{detail.type.toUpperCase()}</TagLabel>
                  </Tag>
                </Text>
              </HStack>
              <Box mt={2}>
                <Text fontSize="sm" color={textColor}>
                  Raw Data:
                </Text>
                <Code
                  p={2}
                  mt={1}
                  borderRadius="md"
                  bg={detailBg}
                  maxH="100px"
                  overflowY="auto"
                  whiteSpace="pre-wrap"
                  wordBreak="break-all"
                  fontSize="xs"
                  color={textColor}
                >
                  {JSON.stringify(detail.data, null, 2)}
                </Code>

                {detail.data.score !== undefined && (
                  <Text fontSize="sm" mt={2} color={infoColor}>
                    Score:{" "}
                    <Text as="span" fontWeight="bold">
                      {detail.data.score}
                    </Text>
                  </Text>
                )}

                {renderSection(
                  "Strengths",
                  detail.data.strengths,
                  FaCheckCircle,
                  successColor,
                )}
                {renderSection(
                  "Weaknesses",
                  detail.data.weaknesses,
                  FaExclamationTriangle,
                  warningColor,
                )}

                {renderSection(
                  "Recommendations",
                  detail.data.recommendations,
                  FaLightbulb,
                  infoColor,
                )}
                {renderScores(detail.data.scores_by_category)}
                {detail.data.executive_summary && (
                  <Box
                    mt={4}
                    p={3}
                    borderWidth="1px"
                    borderRadius="md"
                    bg={detailBg}
                    borderColor={borderColor}
                  >
                    <HStack mb={2}>
                      <Icon as={MdInfoOutline} color={infoColor} />
                      <Text
                        fontWeight="semibold"
                        fontSize="sm"
                        color={textColor}
                      >
                        Executive Summary:
                      </Text>
                    </HStack>
                    <Text fontSize="sm" color={textColor}>
                      {detail.data.executive_summary}
                    </Text>
                  </Box>
                )}

                {renderSection(
                  "Key Risks",
                  detail.data.key_risks,
                  FaShieldAlt,
                  errorColor,
                )}
                {renderSection(
                  "Strategic Recommendations",
                  detail.data.strategic_recommendations,
                  FaLightbulb,
                  successColor,
                )}

                {detail.data.features &&
                  Array.isArray(detail.data.features) &&
                  detail.data.features.length > 0 && (
                    <Box
                      mt={4}
                      p={3}
                      borderWidth="1px"
                      borderRadius="md"
                      bg={detailBg}
                      borderColor={borderColor}
                    >
                      <HStack mb={2}>
                        <Icon as={FaLightbulb} color={infoColor} />
                        <Text
                          fontWeight="semibold"
                          fontSize="xs"
                          color={textColor}
                        >
                          Key Features Mentioned:
                        </Text>
                      </HStack>

                      <VStack align="start" spacing={0.5}>
                        {detail.data.features.map((feature: any, i: number) => (
                          <Text key={i} fontSize="xs" color={textColor}>
                            -{" "}
                            <Text as="span" fontWeight="bold">
                              {feature.feature}:
                            </Text>{" "}
                            Readiness: {feature.readiness}
                          </Text>
                        ))}
                      </VStack>
                    </Box>
                  )}
              </Box>
            </Box>
          ))}
        </VStack>
      </Collapse>

      {hasError && (
        <Text color={errorColor} marginTop="4" textAlign="center">
          Analysis failed. Please check the console for more details.
        </Text>
      )}
    </VStack>
  );
};

export default ProgressDisplay;
