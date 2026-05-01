import { Button, VStack, useToast } from "@chakra-ui/react";
import axios from "../utils/apiClient";

export default function ResultsActions({ report, shareUrl }) {
  const toast = useToast();

  const downloadPDF = async () => {
    const res = await axios.post("/api/pdf/generate", report, {
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement("a");
    a.href = url;
    a.download = `SmartTasks-AI-Report-${report.score}%.pdf`;
    a.click();
  };

  return (
    <VStack spacing={4} mt={8}>
      <Button colorScheme="purple" size="lg" onClick={downloadPDF}>
        Download PDF Report
      </Button>
      <Button colorScheme="blue" size="lg">
        Email to Boss
      </Button>
      <Button colorScheme="teal" size="lg">
        Email to Team
      </Button>
      <Button colorScheme="green" size="lg">
        Unlock Deeper Analysis (5 questions)
      </Button>
    </VStack>
  );
}
