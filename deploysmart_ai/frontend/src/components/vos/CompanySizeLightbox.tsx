import React from 'react';
import { 
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, 
  SimpleGrid, VStack, Heading, Text, Button, useDisclosure, Badge 
} from '@chakra-ui/react';
import { useVOS } from './VOSEngine';

export const CompanySizeLightbox = () => {
  const { setOrgSize, setStageRank } = useVOS();
  const { isOpen, onClose } = useDisclosure({ defaultIsOpen: true });

  const sectors = [
    { id: 'small', label: 'STARTUP', seats: '1-50', focus: 'Safety Caps' },
    { id: 'medium', label: 'MID-MARKET', seats: '51-500', focus: 'Compliance' },
    { id: 'large', label: 'ENTERPRISE', seats: '501+', focus: 'Audit Trailing' },
    { id: 'gov', label: 'GOVERNMENT', seats: 'Sovereign', focus: 'Invariant Control' },
    { id: 'kritis', label: 'KRITIS', seats: 'Critical', focus: 'Zero-Friction' }
  ];

  const handleSelect = (size: string) => {
    const options = sectors.map(s => s.id);
    const selected = size === 'random' ? options[Math.floor(Math.random() * options.length)] : size;
    setOrgSize(selected);
    setStageRank(1);
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={() => {}} isCentered size="6xl">
      <ModalOverlay backdropFilter="blur(25px)" bg="rgba(0,0,0,0.9)" />
      <ModalContent bg="#0a0f1e" borderRadius="60px" p={10} className="vos-glass" border="2px solid" borderColor="brand.electricBlue">
        <ModalHeader textAlign="center">
          <Heading className="font-burst" size="2xl">CALIBRATE MECHANICAL SCALE</Heading>
          <Text mt={4} color="whiteAlpha.600">Systems must define organization boundaries to enforce magnification invariants.</Text>
        </ModalHeader>
        <ModalBody>
          <SimpleGrid columns={{ base: 1, md: 5 }} spacing={4} mt={10}>
            {sectors.map((s) => (
              <VStack 
                key={s.id} p={8} bg="whiteAlpha.50" borderRadius="3xl" cursor="pointer" 
                transition="all 0.2s" _hover={{ bg: 'brand.electricBlue', transform: 'translateY(-10px)' }}
                onClick={() => handleSelect(s.id)}
              >
                <Heading size="xs">{s.label}</Heading>
                <Text fontSize="2xs" opacity={0.6}>{s.seats}</Text>
                <Badge mt={4} variant="outline" colorScheme="pink" fontSize="8px">{s.focus}</Badge>
              </VStack>
            ))}
          </SimpleGrid>
          <Button variant="redPill" w="full" h="80px" mt={12} onClick={() => handleSelect('random')}>
            STOCHASTIC SELECTION (RANDOM)
          </Button>
        </ModalBody>
      </ModalContent>
    </Modal>
  );
};