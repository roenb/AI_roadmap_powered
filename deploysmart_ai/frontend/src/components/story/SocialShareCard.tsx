import React, { useState } from 'react';
import { Box, Text, Button, VStack, HStack, Icon, useClipboard, useToast, Badge } from '@chakra-ui/react';
import { FaLinkedin, FaCopy, FaUserTie } from 'react-icons/fa';

interface SocialCardProps {
  question: string;
  answer: string;
  hashtag: string;
}

export const SocialShareCard = ({ question, answer, hashtag }: SocialCardProps) => {
  const { onCopy } = useClipboard(`❓ CHALLENGE: ${question}

💡 INSIGHT: ${answer}

#${hashtag} #IAIso #FutureOfWork`);
  const toast = useToast();
  const [isRevealed, setIsRevealed] = useState(false);

  const handleCopy = () => {
    onCopy();
    toast({ title: "Copied to Clipboard", status: "success", duration: 2000 });
  };

  return (
    <Box mt={6} p={1} bgGradient="linear(to-r, brand.electricBlue, brand.neonPink)" borderRadius="xl">
      <Box bg="blackAlpha.900" p={5} borderRadius="xl" position="relative" overflow="hidden">
        <VStack align="start" spacing={4}>
          <Badge colorScheme="purple" variant="solid">LEADERSHIP CHALLENGE</Badge>
          
          <Text fontSize="md" fontWeight="bold" color="white">
            "{question}"
          </Text>

          {isRevealed ? (
            <Box w="full" p={3} bg="whiteAlpha.100" borderRadius="md" borderLeft="2px solid" borderColor="brand.electricBlue">
              <Text fontSize="sm" color="cyan.300">{answer}</Text>
            </Box>
          ) : (
            <Button size="xs" variant="ghost" color="gray.500" onClick={() => setIsRevealed(true)}>
              Reveal Insight
            </Button>
          )}

          <HStack w="full" pt={2}>
            <Button size="sm" leftIcon={<FaLinkedin />} colorScheme="linkedin" flex={1} onClick={handleCopy}>
              Share to Network
            </Button>
            <Button size="sm" leftIcon={<FaUserTie />} variant="outline" color="gray.300" flex={1} onClick={handleCopy}>
              Ask My Boss
            </Button>
          </HStack>
        </VStack>
      </Box>
    </Box>
  );
};