import React, { useState } from 'react';
import { Button, useToast } from '@chakra-ui/react';
import { FaDownload } from 'react-icons/fa';

interface Props {
  pdfUrl?: string;
  fileName?: string;
}

export default function PDFDownloadButton({ pdfUrl, fileName = 'DeploySmart_Report.pdf' }: Props) {
  const [isLoading, setIsLoading] = useState(false);
  const toast = useToast();

  const downloadPDF = async () => {
    setIsLoading(true);
    try {
      // Mocking the download delay for simulation purposes
      await new Promise(resolve => setTimeout(resolve, 1500));
      
      toast({
        title: "Download Ready",
        description: "The simulation report has been generated.",
        status: "success",
        duration: 3000,
        isClosable: true,
      });
      setIsLoading(false);
    } catch (error) {
      setIsLoading(false);
      toast({
        title: "Download Failed",
        status: "error",
      });
    }
  };

  return (
    <Button
      leftIcon={<FaDownload />}
      colorScheme="purple"
      onClick={downloadPDF}
      isLoading={isLoading}
      variant="solid"
      size="md"
    >
      Download Full Report
    </Button>
  );
}