import React, { useState } from 'react';
import {
  Modal,
  ModalOverlay,
  ModalContent,
  ModalHeader,
  ModalFooter,
  ModalBody,
  ModalCloseButton,
  Button,
  FormControl,
  FormLabel,
  Input,
  VStack,
  Text
} from '@chakra-ui/react';

// [FIX] Explicitly define the interface to satisfy the TypeScript compiler
export interface EntryLightboxProps {
  isOpen: boolean;
  onClose: () => void;
  onComplete: (data: any) => void;
  occupations?: string[];
}

export const EntryLightbox: React.FC<EntryLightboxProps> = ({
  isOpen,
  onClose,
  onComplete,
  occupations: initialOccupations = [],
}) => {
  const [occupation, setOccupation] = useState('');

  const handleSubmit = () => {
    onComplete({ occupation });
    onClose();
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} isCentered>
      <ModalOverlay backdropFilter="blur(5px)" />
      <ModalContent bg="black" border="1px solid" borderColor="cyan.500" color="white">
        <ModalHeader>Manual Data Injection</ModalHeader>
        <ModalCloseButton />
        <ModalBody>
          <VStack spacing={4} align="stretch">
            <Text color="gray.400" fontSize="sm">
              Inject specific parameters into the forecast engine.
            </Text>
            <FormControl>
              <FormLabel color="cyan.300">Target Occupation</FormLabel>
              <Input
                placeholder="e.g. Data Analyst"
                value={occupation}
                onChange={(e) => setOccupation(e.target.value)}
                bg="whiteAlpha.100"
                borderColor="whiteAlpha.300"
                _focus={{ borderColor: "cyan.400" }}
              />
            </FormControl>
          </VStack>
        </ModalBody>
        <ModalFooter>
          <Button variant="ghost" mr={3} onClick={onClose} color="gray.500">Cancel</Button>
          <Button colorScheme="cyan" onClick={handleSubmit}>Run Simulation</Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
};

export default EntryLightbox;