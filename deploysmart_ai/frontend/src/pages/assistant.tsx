import { Box, Textarea, Button, VStack, Text } from "@chakra-ui/react";
import { useState } from "react";
import { apiClient } from "../utils/apiClient";

export default function AssistantPage() {
  const [input, setInput] = useState("");
  const [response, setResponse] = useState(
    "Ask me about AI Roadmapping or Readiness!",
  );
  const [loading, setLoading] = useState(false);

  const handleSendMessage = async () => {
    setLoading(true);
    setResponse("Thinking...");
    try {
      const res = await apiClient.post("/chat", { message: input });
      setResponse(res.data.response);
    } catch (err) {
      console.error(err);
      setResponse("An error occurred.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <Box p={8}>
      <VStack spacing={4} align="stretch">
        <Box
          p={4}
          borderWidth="1px"
          borderRadius="lg"
          minH="200px"
          overflowY="auto"
        >
          <Text whiteSpace="pre-wrap">{response}</Text>
        </Box>
        <Textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Type your message..."
          isDisabled={loading}
        />
        <Button
          onClick={handleSendMessage}
          colorScheme="blue"
          isLoading={loading}
        >
          Send
        </Button>
      </VStack>
    </Box>
  );
}
