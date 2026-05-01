import React, { useState, useEffect } from 'react';
import {
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalBody,
  ModalFooter,
  Button,
  Text,
  VStack,
  Heading,
  Box,
  useDisclosure,
  Badge,
  Divider
} from '@chakra-ui/react';
import { useTranslation } from 'react-i18next';

export const PrivacyConsensusModal = () => {
  const { isOpen, onOpen, onClose } = useDisclosure();
  const { t } = useTranslation('common');

  useEffect(() => {
    const consent = localStorage.getItem('deploysmart_ai-sovereign-consent');
    if (!consent) {
      onOpen();
    }
  }, [onOpen]);

  const handleAccept = () => {
    localStorage.setItem('deploysmart_ai-sovereign-consent', 'true');
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={() => {}} closeOnOverlayClick={false} size="xl" isCentered>
      <ModalOverlay backdropFilter="blur(20px) contrast(120%)" />
      <ModalContent bg="rgba(2, 6, 23, 0.95)" borderRadius="5xl" border="1px solid" borderColor="cyan.500" color="white" p={6}>
        <ModalHeader>
          <VStack align="start" spacing={1}>
            <Badge colorScheme="cyan" variant="solid">SOVEREIGN AGREEMENT</Badge>
            <Heading size="lg">Mechanical Data Privacy</Heading>
          </VStack>
        </ModalHeader>
        <ModalBody>
          <VStack align="start" spacing={4}>
            <Text fontSize="sm" color="whiteAlpha.800">
              By engaging with the deploysmart_ai VOS Engine, you acknowledge that your inputs are governed by Layer 5 mechanical invariants.
            </Text>
            <Box p={4} bg="whiteAlpha.50" borderRadius="2xl" border="1px solid" borderColor="whiteAlpha.100">
              <Text fontSize="xs" color="whiteAlpha.600">
                We do not harvest identity. We track "Organizational Mass" to calibrate containment pressure. Your sovereign IP remains local until specifically authorized via Sovereign Token.
              </Text>
            </Box>
            <Divider borderColor="whiteAlpha.200" />
            <Text fontSize="xs" color="whiteAlpha.500">
              Reference: EU AI Act Article 9 (Risk Management) & GDPR Right to be Forgotten (Mechanical Erasure L2).
            </Text>
          </VStack>
        </ModalBody>
        <ModalFooter>
          <Button 
            w="full" 
            bg="cyan.500" 
            color="black" 
            borderRadius="full" 
            _hover={{ bg: 'cyan.400' }} 
            onClick={handleAccept}
          >
            ACKNOWLEDGE INVARIANTS
          </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
};