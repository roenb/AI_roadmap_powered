import React from 'react';
import { Box, VStack, Heading, Text, Badge, Icon, SimpleGrid, FormControl, Select, Tooltip, IconButton, useDisclosure } from '@chakra-ui/react';
import { keyframes } from '@emotion/react';
import { useTranslation } from 'next-i18next';
import { useUserProfile } from '../context/UserProfileContext';
import { FaFingerprint } from 'react-icons/fa';
import { DataLiberationModal } from './DataLiberationModal'; // Import for Parallel Funnel

const pulseRing = keyframes`0% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(255, 0, 122, 0.7); } 70% { transform: scale(1.05); box-shadow: 0 0 0 15px rgba(255, 0, 122, 0); } 100% { transform: scale(0.95); box-shadow: 0 0 0 0 rgba(255, 0, 122, 0); }`;

export const HeroSection = ({ viewMode, setViewMode }: any) => {
  const { t } = useTranslation(['simulator', 'common']);
  const { profile, updateIndustry, updateJob } = useUserProfile() as any;
  const { isOpen, onOpen, onClose } = useDisclosure(); // Local control for Parallel Path

  const STORY = {
    anon: { 
      l1: "DATA", l2: "INVISIBILITY", l3: "PROTOCOL", 
      desc: "If you are not part of the data, you are overlooked. Systems are making decisions about your future of work without your input."
    },
    guest: { 
      l1: "STRUCTURAL", l2: "ALIGNMENT", l3: "INITIATED", 
      desc: `Node Calibration for ${profile?.industry || 'General Sector'} is active. Displacement modeling live.` 
    }
  };

  const isGuest = !!(profile?.industry && profile.industry !== '');
  const tier = isGuest ? 'guest' : 'anon';

  return (
    <VStack spacing={12} w="full" py={20} px={6} position="relative" zIndex={2}>
      <VStack spacing={6} textAlign="center" maxW="4xl" mx="auto">
        {tier === 'anon' && (
          <Tooltip label="Parallel Path: Connect LinkedIn to secure your node instantly" hasArrow placement="top">
            <IconButton
              aria-label="Connect LinkedIn"
              icon={<FaFingerprint />}
              onClick={onOpen}
              variant="outline"
              colorScheme="pink"
              size="xl"
              isRound
              p={10}
              fontSize="40px"
              animation={`${pulseRing} 2s infinite ease-in-out`}
              borderWidth="2px"
              mb={8}
              _hover={{ bg: "rgba(255,0,122,0.1)" }}
            />
          </Tooltip>
        )}
        
        <Heading className="font-burst" sx={{ fontSize: '72px', fontWeight: '900', lineHeight: '0.9' }}>
          {(t(`hero.${tier}.l1`) !== `hero.${tier}.l1`) ? t(`hero.${tier}.l1`) : STORY[tier].l1}<br />
          <span style={{ color: tier === 'anon' ? '#4A5568' : '#00F2FF' }}>
            {(t(`hero.${tier}.l2`) !== `hero.${tier}.l2`) ? t(`hero.${tier}.l2`) : STORY[tier].l2}
          </span> <span style={{ color: '#FF007A' }}>
            {(t(`hero.${tier}.l3`) !== `hero.${tier}.l3`) ? t(`hero.${tier}.l3`) : STORY[tier].l3}
          </span>
        </Heading>

        <Box p={tier === 'anon' ? 12 : 0} bg={tier === 'anon' ? 'rgba(255,0,122,0.05)' : 'transparent'} border={tier === 'anon' ? '1px solid #FF007A33' : 'none'} borderRadius="4px">
           {tier === 'anon' && <Badge colorScheme="red" variant="solid" mb={4}>SIGNAL LOST: INVISIBLE NODE</Badge>}
           <Text fontSize="2xl" color="whiteAlpha.800" lineHeight="1.4">
             {(t(`hero.${tier}.desc`) !== `hero.${tier}.desc`) ? t(`hero.${tier}.desc`) : STORY[tier].desc}
           </Text>
        </Box>

        <SimpleGrid columns={[1, null, 2]} spacing={4} w="full" maxW="800px" mt={8}>
          <FormControl>
            <Select placeholder="Identify Industry" value={profile?.industry} onChange={(e) => updateIndustry(e.target.value)} bg="black" h="60px" borderRadius="4px" borderColor="whiteAlpha.300">
              <option value="Finance">Finance</option>
              <option value="Tech">Technology</option>
              <option value="Healthcare">Healthcare</option>
            </Select>
          </FormControl>
          <FormControl>
            <Select placeholder="Identify Job Node" value={profile?.job} onChange={(e) => updateJob(e.target.value)} bg="black" h="60px" borderRadius="4px" borderColor="whiteAlpha.300">
               <option value="Manager">Management</option>
               <option value="Engineer">Engineering</option>
            </Select>
          </FormControl>
        </SimpleGrid>
      </VStack>

      {/* THE PARALLEL FUNNEL MODAL */}
      <DataLiberationModal isOpen={isOpen} onClose={onClose} />
    </VStack>
  );
};