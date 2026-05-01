import React from 'react';
import { Box, VStack, Text, Button, Input, HStack, Icon, Tooltip } from '@chakra-ui/react';
import { FaLinkedin, FaEnvelope } from 'react-icons/fa';

export const NewsletterCard = () => (
  <Box className="glass-panel" p={6} borderLeft="4px solid" borderColor="#00F2FF">
    <VStack align="start" spacing={4}>
      <HStack color="#00F2FF">
        <Icon as={FaEnvelope} />
        <Text fontSize="xs" fontWeight="900" letterSpacing="2px">WEEKLY NEURAL FEED</Text>
      </HStack>
      <Text fontSize="sm" color="whiteAlpha.700">Stay synchronized with magnified AGI signals. Backpropagation enabled.</Text>
      <HStack w="full">
        <Input placeholder="Email Address" size="sm" borderRadius="4px" bg="whiteAlpha.100" border="none" color="white" />
        <Button size="sm" bg="#00F2FF" color="black" borderRadius="4px" _hover={{ bg: "white" }}>JOIN</Button>
      </HStack>
    </VStack>
  </Box>
);

export const LinkedInUploadCard = () => (
  <Box className="glass-panel" p={6} borderLeft="4px solid" borderColor="#0077B5">
    <VStack align="start" spacing={4}>
      <HStack color="#0077B5">
        <Icon as={FaLinkedin} />
        <Text fontSize="xs" fontWeight="900" letterSpacing="2px">STRUCTURAL ALIGNMENT</Text>
      </HStack>
      <Text fontSize="sm" color="whiteAlpha.700">Individual trajectory remains stochastic until history is synced.</Text>
      <Tooltip label="REGAIN YOUR POWER: SYNC HISTORY TO CONTAIN YOUR DISPLACEMENT" placement="top" hasArrow>
        <Button className="linkedin-vos-pulse" w="full" h="50px" leftIcon={<FaLinkedin />} color="white" borderRadius="4px">
          ANALYZE MY HISTORY
        </Button>
      </Tooltip>
    </VStack>
  </Box>
);