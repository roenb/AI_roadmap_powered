import React, { useState } from 'react';
import { 
  VStack, Box, Text, Slider, SliderTrack, SliderFilledTrack, SliderThumb, 
  Button, Badge, Tooltip, Icon, useDisclosure, 
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalBody, ModalCloseButton,
  Textarea, HStack, IconButton
} from '@chakra-ui/react';
import { FaInfoCircle, FaShareAlt, FaChevronLeft, FaChevronRight } from 'react-icons/fa';
import { useVOS } from './VOSEngine';

export const EmergentController = () => {
  const { magnification, setMagnification, stageRank, setStageRank } = useVOS();
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [postIndex, setPostIndex] = useState(0);

  const shareVariants = [
    { 
      tag: "THE VISIONARY", 
      text: `Observing the emergence of AGI via @deploysmart_ai. At ${(magnification || 0).toFixed(1)}x magnification, the manifold of human friction begins to dissolve into pure digitalization. #deploysmart_ai #AGI #FutureOfWork` 
    },
    { 
      tag: "THE MECHANICAL", 
      text: "Intelligence is no longer linear. I just calibrated the Neural Core to Stage " + stageRank + ". The boardwalk is shifting. #EngineeringTheFuture #deploysmart_ai" 
    },
    { 
      tag: "THE PHILOSOPHER", 
      text: "If a thought bursts in a digital void, does it leave a shadow? Calibrating my cognitive invariants with deploysmart_ai. #NeuralEmergence #AI" 
    }
  ];

  return (
    <>
      <VStack 
        className="vos-glass" p={10} borderRadius="30px" w="450px" 
        position="fixed" bottom="40px" right="40px" zIndex={100} spacing={8} align="stretch"
      >
        <HStack justify="space-between">
          <Badge colorScheme="purple" px={3} borderRadius="full">NEURAL_CONTROL</Badge>
          <Tooltip label="SHHH: Click anywhere on the void to burst new neural nodes. Rapid clicks magnify the burst intensity." placement="top" hasArrow>
            <Box cursor="help"><Icon as={FaInfoCircle} color="whiteAlpha.600" /></Box>
          </Tooltip>
        </HStack>
        
        <Box>
          <Text fontSize="xs" mb={4} opacity={0.6}>EMERGENCE STAGE: {stageRank}</Text>
          <Slider min={1} max={14} value={stageRank} onChange={setStageRank}>
            <SliderTrack bg="whiteAlpha.200"><SliderFilledTrack bg="brand.electricBlue" /></SliderTrack>
            <SliderThumb boxSize={6} />
          </Slider>
        </Box>

        <Box>
          <Text fontSize="xs" mb={4} opacity={0.6}>NEURAL DENSITY: {magnification?.toFixed(1)}x</Text>
          <Slider min={1} max={108} value={magnification} onChange={setMagnification}>
            <SliderTrack bg="whiteAlpha.200"><SliderFilledTrack bg="brand.neonPink" /></SliderTrack>
            <SliderThumb boxSize={6} />
          </Slider>
        </Box>

        <Button variant="redPill" h="70px" leftIcon={<FaShareAlt />} onClick={onOpen}>
          SHARE NEURAL SNAPSHOT
        </Button>
      </VStack>

      <Modal isOpen={isOpen} onClose={onClose} isCentered size="xl">
        <ModalOverlay backdropFilter="blur(20px)" />
        <ModalContent className="vos-glass" bg="rgba(5,10,20,0.9)" border="1px solid" borderColor="brand.neonPink" color="white" borderRadius="40px" p={6}>
          <ModalHeader className="font-burst">TRANSMIT NEURAL DATA</ModalHeader>
          <ModalCloseButton />
          <ModalBody>
            <VStack spacing={6}>
              <HStack w="full" justify="space-between">
                <Badge colorScheme="red">{shareVariants[postIndex].tag}</Badge>
                <HStack>
                  <IconButton aria-label="prev" icon={<FaChevronLeft />} size="xs" variant="ghost" onClick={() => setPostIndex((postIndex - 1 + shareVariants.length) % shareVariants.length)} />
                  <IconButton aria-label="next" icon={<FaChevronRight />} size="xs" variant="ghost" onClick={() => setPostIndex((postIndex + 1) % shareVariants.length)} />
                </HStack>
              </HStack>
              <Textarea 
                value={shareVariants[postIndex].text} 
                h="150px" bg="whiteAlpha.100" border="none" borderRadius="20px" p={6}
                onChange={(e) => { /* Update text logic */ }}
              />
              <Button variant="bluePill" w="full" h="60px">COPY TO CLIPBOARD & TRANSMIT</Button>
            </VStack>
          </ModalBody>
        </ModalContent>
      </Modal>
    </>
  );
};