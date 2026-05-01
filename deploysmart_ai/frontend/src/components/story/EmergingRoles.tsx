import React, { useState } from 'react';
import { Box, SimpleGrid, VStack, Text, Button, Badge, Progress, HStack, Icon } from '@chakra-ui/react';
import { FaCheckCircle, FaRegCircle } from 'react-icons/fa';

const ROLES = [
  { id: 'syn_arch', title: 'Synthetic Data Architect', desc: 'Designing the training realities for AGIs.', demand: 85 },
  { id: 'algo_aud', title: 'Algorithm Auditor', desc: 'Ensuring compliance and ethical alignment.', demand: 92 },
  { id: 'prompt_eng', title: 'Context Engineer', desc: 'Crafting the narrative constraints for models.', demand: 70 },
  { id: 'human_loop', title: 'Sovereign Validator', desc: 'The final "Human in the Loop" sign-off.', demand: 60 }
];

export const EmergingRoles = () => {
  const [selected, setSelected] = useState<string | null>(null);

  return (
    <Box mt={6} p={6} className="vos-glass" border="1px solid" borderColor="cyan.700" borderRadius="xl">
      <VStack align="start" spacing={6}>
        <Box>
          <Badge colorScheme="purple" mb={2}>CAREER MIGRATION</Badge>
          <Text fontSize="lg" fontWeight="bold" color="white">Which emerging role fits you?</Text>
          <Text fontSize="sm" color="gray.400">Based on your likely trajectory, these roles will dominate 2027.</Text>
        </Box>

        <SimpleGrid columns={{ base: 1, md: 2 }} spacing={4} w="full">
          {ROLES.map((role) => (
            <Box 
              key={role.id} 
              p={4} 
              bg={selected === role.id ? "whiteAlpha.200" : "blackAlpha.600"} 
              borderRadius="lg" 
              border="1px solid"
              borderColor={selected === role.id ? "cyan.400" : "whiteAlpha.100"}
              cursor="pointer"
              onClick={() => setSelected(role.id)}
              transition="all 0.2s"
              _hover={{ borderColor: "cyan.600", bg: "whiteAlpha.100" }}
            >
              <HStack justify="space-between" mb={2}>
                <Text fontWeight="bold" color={selected === role.id ? "cyan.300" : "white"} fontSize="sm">{role.title}</Text>
                <Icon as={selected === role.id ? FaCheckCircle : FaRegCircle} color={selected === role.id ? "cyan.400" : "gray.600"} />
              </HStack>
              <Text fontSize="xs" color="gray.400" mb={3} h="32px">{role.desc}</Text>
              <HStack spacing={2}>
                <Text fontSize="10px" color="purple.300">DEMAND</Text>
                <Progress value={role.demand} size="xs" colorScheme="purple" w="full" borderRadius="full" />
              </HStack>
            </Box>
          ))}
        </SimpleGrid>
      </VStack>
    </Box>
  );
};