import { Box, Heading, Textarea, Button, VStack } from "@chakra-ui/react";
import { useState } from "react";
import apiClient from "../utils/apiClient";
export default function Feedback() {
  const [value, setValue] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const submit = async () => {
    setSubmitting(true);
    try {
      await apiClient.post("/api/v1/feedback", { message: value });
      setValue("");
    } finally {
      setSubmitting(false);
    }
  };
  return (
    <Box maxW="4xl" mx="auto" p={8}>
      <VStack spacing={4} align="stretch">
        <Heading size="md">Feedback</Heading>
        <Textarea
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="Tell us what you think…"
        />
        <Button onClick={submit} isLoading={submitting} colorScheme="blue">
          Submit
        </Button>
      </VStack>
    </Box>
  );
}
