/**
 * CEO Challenge Component.
 * Reintroduces actionable, forecast-driven questions for leadership.
 */
import React from "react";
import {
  Box,
  Heading,
  Text,
  VStack,
  Badge,
  List,
  ListItem,
  ListIcon,
} from "@chakra-ui/react";
import { MdQuestionAnswer } from "react-icons/md";

interface CEOChallengeProps {
  riskLevel: number;
  occupation: string;
}

export const CEOChallenge: React.FC<CEOChallengeProps> = ({
  riskLevel,
  occupation,
}) => {
  const getQuestions = () => {
    if (riskLevel > 70)
      return [
        "How is our organization supporting reskilling for roles high in automation risk?",
        "What is our strategic buffer for talent displacement over the next 36 months?",
        "Are we prioritizing AI augmentation or pure automation in this department?",
      ];
    return [
      "How can we leverage AI to expand our current service capacity by 50%?",
      "What new revenue streams can we build using the AI-augmented tasks in my role?",
      "What is the roadmap for internal AI literacy training?",
    ];
  };

  return (
    <Box
      p={6}
      bg="orange.50"
      borderRadius="lg"
      borderLeft="5px solid"
      borderColor="orange.400"
    >
      <VStack align="start" spacing={3}>
        <Heading size="md">CEO Strategy Challenge</Heading>
        <Text fontSize="sm">
          Based on the <strong>{occupation}</strong> forecast, here are 3
          high-leverage questions to ask your leadership:
        </Text>
        <List spacing={3}>
          {getQuestions().map((q, i) => (
            <ListItem key={i} display="flex" alignItems="start">
              <ListIcon as={MdQuestionAnswer} color="orange.500" mt={1} />
              <Text fontWeight="medium">{q}</Text>
            </ListItem>
          ))}
        </List>
      </VStack>
    </Box>
  );
};
