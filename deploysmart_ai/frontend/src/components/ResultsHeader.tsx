import { Box, Heading, Text, Progress } from "@chakra-ui/react";

export default function ResultsHeader({
  score,
  industry,
  ranking,
  beatPercent,
}) {
  return (
    <Box
      textAlign="center"
      py={12}
      bgGradient="linear(to-r, blue.700, purple.700)"
      color="white"
      borderRadius="xl"
    >
      <Heading fontSize="7xl">{score}%</Heading>
      <Text fontSize="3xl" mt={4}>
        AI Readiness Score
      </Text>
      <Text fontSize="2xl" mt={8} fontWeight="bold">
        {ranking}
      </Text>
      <Text fontSize="xl">
        You outperform {beatPercent}% of {industry} companies
      </Text>
      <Progress
        value={score}
        size="lg"
        colorScheme="green"
        mt={8}
        w="80%"
        mx="auto"
      />
    </Box>
  );
}
