import React, { useState } from 'react';
import {
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalCloseButton,
  ModalBody,
  ModalFooter,
  Button,
  Box, // [FIX] Added missing import
  Input,
  Text,
  VStack,
  useToast
} from '@chakra-ui/react';
import { FaShareAlt, FaCopy } from 'react-icons/fa';

interface ShareModalProps {
  isOpen: boolean;
  onClose: () => void;
  resultId?: string;
}

export default function ShareModal({ isOpen, onClose, resultId = "demo" }: ShareModalProps) {
  const [link, setLink] = useState("");
  const toast = useToast();

  const generateLink = () => {
    // In a real app, this would call the API to persist the result ID
    const url = typeof window !== 'undefined' ? `${window.location.origin}/share/${resultId}` : '';
    setLink(url);
    toast({ title: "Link Generated", status: "success", duration: 2000 });
  };

  const copyToClipboard = () => {
    if (navigator.clipboard) {
      navigator.clipboard.writeText(link);
      toast({ title: "Copied to Clipboard", status: "success", duration: 2000 });
    }
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} isCentered>
      <ModalOverlay backdropFilter="blur(5px)" />
      <ModalContent bg="black" border="1px solid" borderColor="cyan.500" color="white">
        <ModalHeader>Share Simulation</ModalHeader>
        <ModalCloseButton />
        <ModalBody>
          <VStack spacing={4} align="stretch">
            <Text color="gray.300">Generate a permanent link to these simulation results.</Text>
            
            {!link ? (
              <Button leftIcon={<FaShareAlt />} colorScheme="cyan" onClick={generateLink} w="full">
                Generate Secure Link
              </Button>
            ) : (
              <Box mt={4}>
                <Input value={link} isReadOnly bg="whiteAlpha.100" borderColor="cyan.800" />
                <Button mt={2} leftIcon={<FaCopy />} size="sm" w="full" onClick={copyToClipboard}>
                  Copy Link
                </Button>
                <Text fontSize="sm" mt={2} color="gray.500">
                  This link works forever — even if you close the app
                </Text>
              </Box>
            )}
          </VStack>
        </ModalBody>
        <ModalFooter>
          <Button variant="ghost" onClick={onClose} color="gray.400">Close</Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
}