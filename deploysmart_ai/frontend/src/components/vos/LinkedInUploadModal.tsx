import React, { useState } from 'react';
import {
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, 
  ModalCloseButton, Button, VStack, Text, List, ListItem, 
  ListIcon, Box, useToast, Heading
} from '@chakra-ui/react';
import { FaCheckCircle, FaLinkedin, FaUpload } from 'react-icons/fa';

export const LinkedInUploadModal = ({ isOpen, onClose }: { isOpen: boolean; onClose: () => void }) => {
  const [isUploading, setIsUploading] = useState(false);
  const toast = useToast();

  const handleUpload = () => {
    setIsUploading(true);
    setTimeout(() => {
      setIsUploading(false);
      toast({
        title: "Data Synchronized",
        description: "Your professional graph has been integrated into the simulation.",
        status: "success",
        duration: 5000,
      });
      onClose();
    }, 2000);
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} size="xl" isCentered>
      <ModalOverlay backdropFilter="blur(10px)" />
      <ModalContent bg="gray.900" color="white" border="1px solid" borderColor="cyan.900">
        <ModalHeader borderBottom="1px solid" borderColor="whiteAlpha.100">
          <VStack align="start" spacing={1}>
            <Heading size="md" color="cyan.400">LinkedIn Data Integration</Heading>
            <Text fontSize="xs" color="gray.500">PROVISIONING NEURAL CONTEXT</Text>
          </VStack>
        </ModalHeader>
        <ModalCloseButton />
        <ModalBody py={6}>
          <VStack spacing={6} align="stretch">
            <Box p={4} bg="whiteAlpha.50" borderRadius="md">
              <Text fontSize="sm" mb={4} fontWeight="bold">How to get your data:</Text>
              <List spacing={3} color="gray.400" fontSize="sm">
                {/* FIXED: Replaced -> with &gt; to fix 'Unexpected token' build error */}
                <ListItem>
                  <ListIcon as={FaCheckCircle} color="cyan.400" />
                  1. Go to <b>LinkedIn Settings &amp; Privacy</b> -&amp;gt; <b>Data Privacy</b>
                </ListItem>
                <ListItem>
                  <ListIcon as={FaCheckCircle} color="cyan.400" />
                  2. Request <b>"Download larger data archive"</b>
                </ListItem>
                <ListItem>
                  <ListIcon as={FaCheckCircle} color="cyan.400" />
                  3. Wait for the email (approx. 10 mins) and Download ZIP
                </ListItem>
                <ListItem>
                  <ListIcon as={FaCheckCircle} color="cyan.400" />
                  4. <b>Unzip the folder</b> (or upload ZIP)
                </ListItem>
              </List>
            </Box>

            <Button
              leftIcon={<FaLinkedin />}
              colorScheme="linkedin"
              size="lg"
              isLoading={isUploading}
              loadingText="Parsing Graph..."
              onClick={handleUpload}
            >
              Upload Profile.csv
            </Button>
          </VStack>
        </ModalBody>
      </ModalContent>
    </Modal>
  );
};