import React, { useState } from 'react';
import { Box, SimpleGrid, VStack, Heading, Text, Button, Icon, HStack, Badge, Modal, ModalOverlay, ModalContent, ModalBody, ModalCloseButton, useDisclosure, Input, FormControl, FormLabel, Radio, RadioGroup, Stack } from '@chakra-ui/react';
import { FaBuilding, FaUserAstronaut, FaArrowRight, FaChartLine, FaShieldAlt, FaBolt, FaHourglassHalf } from 'react-icons/fa';
import { PricingTable } from './PricingTable';

export const StrategicGuidance = () => {
  const { isOpen, onOpen, onClose } = useDisclosure();
  const [readinessMode, setReadinessMode] = useState<'info' | 'form'>('info');
  const [processingType, setProcessingType] = useState('queue');

  return (
    <>
      {/* WIDE ACTION BAR */}
      <Box w="full" mt={12} pt={8} borderTop="1px solid" borderColor="whiteAlpha.100">
          <SimpleGrid columns={{ base: 1, md: 2 }} spacing={8}>
              
              {/* B2B CARD */}
              <Box p={8} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="cyan.900" _hover={{ borderColor: 'cyan.500' }} transition="all 0.3s">
                  <HStack mb={4}>
                      <Icon as={FaBuilding} color="cyan.400" boxSize={6} />
                      <Heading size="md" color="white">Corporate Readiness</Heading>
                  </HStack>
                  <Text fontSize="sm" color="gray.400" mb={6}>
                      Is your organization exposed? Run the full readiness scan to identify 'Phantom Autonomy' risks across departments.
                  </Text>
                  <Button w="full" colorScheme="cyan" variant="outline" rightIcon={<FaArrowRight />} onClick={() => setReadinessMode('form')}>
                      RUN READINESS SCAN
                  </Button>
              </Box>

              {/* B2C CARD */}
              <Box p={8} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="purple.900" _hover={{ borderColor: 'purple.500' }} transition="all 0.3s">
                  <HStack mb={4}>
                      <Icon as={FaUserAstronaut} color="purple.400" boxSize={6} />
                      <Heading size="md" color="white">Sovereign Membership</Heading>
                  </HStack>
                  <Text fontSize="sm" color="gray.400" mb={6}>
                      Join the daily briefing. Real-time career defense, industry entropy updates, and pivot maps delivered to your inbox.
                  </Text>
                  <Button w="full" colorScheme="purple" rightIcon={<FaShieldAlt />} onClick={onOpen}>
                      VIEW PLANS
                  </Button>
              </Box>

          </SimpleGrid>
      </Box>

      {/* PRICING MODAL */}
      <Modal isOpen={isOpen} onClose={onClose} size="6xl" isCentered>
          <ModalOverlay backdropFilter="blur(10px)" />
          <ModalContent bg="#050A14" border="1px solid" borderColor="purple.500" borderRadius="3xl">
              <ModalCloseButton color="white" />
              <ModalBody p={10}>
                  <PricingTable />
              </ModalBody>
          </ModalContent>
      </Modal>

      {/* READINESS FORM MODAL */}
      <Modal isOpen={readinessMode === 'form'} onClose={() => setReadinessMode('info')} size="xl" isCentered>
          <ModalOverlay backdropFilter="blur(10px)" />
          <ModalContent bg="#050A14" border="1px solid" borderColor="cyan.500" borderRadius="2xl">
              <ModalCloseButton color="white" />
              <ModalBody p={8}>
                  <VStack spacing={6} align="start">
                      <Heading size="lg" color="white">Readiness Scan</Heading>
                      <Text color="gray.400" fontSize="sm">Submit your company profile for a deep analysis.</Text>
                      
                      <FormControl>
                          <FormLabel color="gray.500" fontSize="xs">COMPANY DOMAIN</FormLabel>
                          <Input placeholder="company.com" bg="black" border="1px solid" borderColor="gray.700" color="white" />
                      </FormControl>

                      <Box w="full" p={4} bg="whiteAlpha.100" borderRadius="lg">
                          <RadioGroup onChange={setProcessingType} value={processingType}>
                              <Stack direction="column">
                                  <Radio value="queue" colorScheme="cyan">
                                      <HStack>
                                          <Icon as={FaHourglassHalf} color="gray.400" />
                                          <Text fontSize="sm" color="white">Standard Queue (Free)</Text>
                                          <Badge>2-3 Days</Badge>
                                      </HStack>
                                  </Radio>
                                  <Radio value="expedite" colorScheme="yellow">
                                      <HStack>
                                          <Icon as={FaBolt} color="yellow.400" />
                                          <Text fontSize="sm" color="white">AI Expedite ($9.00)</Text>
                                          <Badge colorScheme="yellow">Instant</Badge>
                                      </HStack>
                                  </Radio>
                              </Stack>
                          </RadioGroup>
                      </Box>

                      <Button w="full" colorScheme="cyan" onClick={() => setReadinessMode('info')}>
                          {processingType === 'expedite' ? "PROCEED TO PAYMENT" : "JOIN QUEUE"}
                      </Button>
                  </VStack>
              </ModalBody>
          </ModalContent>
      </Modal>
    </>
  );
};