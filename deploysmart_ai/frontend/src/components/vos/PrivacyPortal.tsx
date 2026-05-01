import React from 'react';
import { Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalFooter, Button, Text, VStack, Heading, Box, Badge } from '@chakra-ui/react';
import { useVOS } from './VOSEngine';

export const PrivacyPortal = ({ isOpen, onClose, onPurge }: any) => {
  const { orgSize } = useVOS();
  
  const authorityMap: any = {
    startup: { title: "DATA RESIDENCY", tone: "Standard privacy compliance for R&D protection.", badge: "DPR v1" },
    enterprise: { title: "GOVERNANCE AUDIT", tone: "Corporate liability warning: Data purging clears audit trails.", badge: "ISO-PURGE" },
    government: { title: "SOVEREIGN CLEARANCE", tone: "Classified data handling protocol: Purging is a mandatory security reset.", badge: "GOV-CLEAR" },
    infrastructure: { title: "KINETIC SAFETY AUDIT", tone: "Critical Infrastructure Alert: Resetting session clears safety-invariant history.", badge: "CRIT-INFRA" }
  };

  const config = authorityMap[orgSize] || authorityMap.startup;

  return (
    <Modal isOpen={isOpen} onClose={onClose} isCentered size="xl">
      <ModalOverlay backdropFilter="blur(20px) contrast(150%)" />
      <ModalContent bg="rgba(2, 6, 23, 0.9)" border="2px solid" borderColor="#FF5A5F" borderRadius="4xl" color="white">
        <ModalHeader borderBottom="1px solid" borderColor="whiteAlpha.200">
          <VStack align="start" spacing={1}>
            <Badge colorScheme="red">{config.badge}</Badge>
            <Heading size="md" letterSpacing="widest">{config.title}</Heading>
          </VStack>
        </ModalHeader>
        <ModalBody py={8}>
          <VStack align="start" spacing={6}>
            <Text fontSize="lg" fontWeight="bold">{config.tone}</Text>
            <Text color="whiteAlpha.700">
              The Right to be Forgotten is a mechanical invariant. By proceeding, you will purge the internal weights of this session.
            </Text>
          </VStack>
        </ModalBody>
        <ModalFooter bg="whiteAlpha.50" borderRadius="0 0 4xl 4xl">
          <Button variant="ghost" onClick={onClose} color="whiteAlpha.600">CANCEL</Button>
          <Button bg="#FF5A5F" _hover={{ bg: 'red.600' }} onClick={onPurge}>PURGE REALITY</Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
};