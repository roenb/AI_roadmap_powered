import React, { useState } from 'react';
import { Box, VStack, Text, Button, Icon, Input, useToast, Progress } from '@chakra-ui/react';
import { FaCloudUploadAlt, FaFilePdf, FaCheckCircle } from 'react-icons/fa';
import { motion } from 'framer-motion';

const MotionBox = motion(Box);

export const ResumeUploadModal = ({ userId, onClose }: { userId: number, onClose: () => void }) => {
  const [isUploading, setIsUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const toast = useToast();

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (!file) return;

      setIsUploading(true);
      setProgress(20);

      // Simulation of upload progress
      const interval = setInterval(() => {
          setProgress(p => Math.min(p + 10, 90));
      }, 200);

      const formData = new FormData();
      formData.append('user_id', userId.toString());
      formData.append('file', file);

      try {
          const res = await fetch(`${process.env.NEXT_PUBLIC_BACKEND_URL || 'http://localhost:8000'}/api/v1/user/upload_resume`, {
              method: 'POST',
              body: formData
          });

          clearInterval(interval);
          setProgress(100);

          if (!res.ok) throw new Error("Upload failed");

          toast({
              title: "Resume Analyzed",
              description: "We've extracted your skills and updated your coaching plan.",
              status: "success"
          });
          
          setTimeout(() => {
              setIsUploading(false);
              onClose();
          }, 1000);

      } catch (err) {
          clearInterval(interval);
          setIsUploading(false);
          toast({ title: "Error", status: "error" });
      }
  };

  return (
    <MotionBox
        initial={{ opacity: 0, scale: 0.9 }} animate={{ opacity: 1, scale: 1 }}
        bg="gray.900" p={8} borderRadius="xl" border="1px solid" borderColor="cyan.800"
        textAlign="center"
        maxW="400px" mx="auto"
    >
        <VStack spacing={6}>
            <Icon as={FaCloudUploadAlt} w={12} h={12} color="cyan.400" />
            <Box>
                <Text color="white" fontWeight="bold" fontSize="lg">Deepen the Simulation</Text>
                <Text color="gray.400" fontSize="sm">Upload your resume (PDF) to give the AI Coach full visibility into your hidden skills.</Text>
            </Box>
            
            {isUploading ? (
                <Box w="full">
                    <Text color="cyan.300" mb={2} fontSize="xs">PARSING VECTORS...</Text>
                    <Progress value={progress} size="sm" colorScheme="cyan" hasStripe isAnimated />
                </Box>
            ) : (
                <Box position="relative" w="full">
                    <Button w="full" colorScheme="cyan" variant="outline" leftIcon={<FaFilePdf />}>
                        SELECT PDF RESUME
                    </Button>
                    <Input 
                        type="file" 
                        height="100%" width="100%" position="absolute" top={0} left={0} opacity={0} cursor="pointer"
                        accept=".pdf"
                        onChange={handleFileChange}
                    />
                </Box>
            )}
        </VStack>
    </MotionBox>
  );
};