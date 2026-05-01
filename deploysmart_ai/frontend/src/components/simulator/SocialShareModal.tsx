import React, { useState, useEffect } from 'react';
import {
  Modal, ModalOverlay, ModalContent, ModalHeader, ModalCloseButton,
  ModalBody, ModalFooter, Button, Text, VStack, Textarea, Box,
  useToast, IconButton, Tooltip, SimpleGrid, Icon, Link, HStack
} from '@chakra-ui/react';
import { 
  FaTwitter, FaLinkedin, FaFacebook, FaReddit, 
  FaEnvelope, FaCopy, FaQuora 
} from 'react-icons/fa';
import { useTranslation } from 'next-i18next';

interface SocialShareModalProps {
  isOpen: boolean;
  onClose: () => void;
  simulationResult?: string;
}

export const SocialShareModal = ({ isOpen, onClose, simulationResult }: SocialShareModalProps) => {
  const { t } = useTranslation('simulator');
  const toast = useToast();

  // 1. Viral Anchoring Constants
  const domain = "deploysmart_ai.org";
  const primaryHashtag = "#deploysmart_ai";
  const safetyHashtags = "#AISafety #AGI #Standardization";

  // 2. Updated Presets with Domain and Hashtag integration
  const presets = [
    t('share.presets.1', `Mind Blown. 🤯 The deploysmart_ai Simulation just predicted my industry's collapse. Validate at ${domain} ${primaryHashtag} ${safetyHashtags}`),
    t('share.presets.2', `I just ran the 'Oligarchy' scenario at ${domain}. We are not ready for this. ${primaryHashtag} #Risk #AISafety`),
    t('share.presets.3', `deploysmart_ai Forecast: The divergence happens in 2026. See where your organization stands: ${domain} ${primaryHashtag} #FutureOfWork`),
    t('share.presets.4', `System Breached. The Ghost Variables have taken control at ${domain}. ${primaryHashtag} #RedPill #AGI`)
  ];

  const [shareText, setShareText] = useState('');

  useEffect(() => {
    if (isOpen) {
      // Logic: Ensure the primary hashtag and domain are appended even to custom results
      const baseText = simulationResult || presets[0];
      const anchoredText = baseText.includes(domain) ? baseText : `${baseText}\n\nValidate at ${domain} ${primaryHashtag}`;
      setShareText(anchoredText);
    }
  }, [isOpen, simulationResult]);

  const handleCopy = () => {
    navigator.clipboard.writeText(shareText);
    toast({ title: t('share.copied', "Copied to clipboard"), status: "success", duration: 2000, position: "top" });
  };

  const handleShare = (platform: string) => {
    const text = encodeURIComponent(shareText);
    const url = encodeURIComponent(`https://${domain}`);
    
    let shareUrl = "";
    switch (platform) {
      case 'twitter': shareUrl = `https://twitter.com/intent/tweet?text=${text}`; break;
      case 'linkedin': shareUrl = `https://www.linkedin.com/sharing/share-offsite/?url=${url}`; break;
      case 'reddit': shareUrl = `https://www.reddit.com/submit?url=${url}&title=${text}`; break;
      case 'facebook': shareUrl = `https://www.facebook.com/sharer/sharer.php?u=${url}`; break;
      case 'quora': shareUrl = `https://www.quora.com/share?url=${url}&title=${text}`; break;
      case 'email': shareUrl = `mailto:?subject=${encodeURIComponent(t('share.email_subject', 'AI Simulation Result'))}&body=${text}`; break;
    }
    if (shareUrl) window.open(shareUrl, '_blank');
  };

  return (
    <Modal isOpen={isOpen} onClose={onClose} size="xl" isCentered>
      <ModalOverlay backdropFilter="blur(12px)" bg="rgba(0,0,0,0.8)" />
      <ModalContent bg="#050a14" border="1px solid" borderColor="cyan.500" borderRadius="xl">
        <ModalHeader color="white" borderBottom="1px solid" borderColor="whiteAlpha.100">
          {t('share.title', 'Broadcast Result')}
        </ModalHeader>
        <ModalCloseButton color="gray.400" _hover={{ color: "white" }} />
        
        <ModalBody py={6}>
          <VStack spacing={6} align="stretch">
            <Box>
              <Text fontSize="sm" color="gray.400" mb={3} fontWeight="bold">
                {t('share.select_protocol', 'Select Narrative Protocol:')}
              </Text>
              <VStack spacing={2} align="stretch" maxH="150px" overflowY="auto">
                {presets.map((preset, idx) => (
                  <Box key={idx} as="button" onClick={() => setShareText(preset)} textAlign="left" p={3} borderRadius="md"
                    bg={shareText === preset ? "cyan.900" : "whiteAlpha.100"} border="1px solid"
                    borderColor={shareText === preset ? "cyan.400" : "transparent"} fontSize="xs" fontFamily="mono"
                  >
                    {preset}
                  </Box>
                ))}
              </VStack>
            </Box>

            <Box position="relative">
              <Textarea value={shareText} onChange={(e) => setShareText(e.target.value)}
                bg="black" border="1px solid" borderColor="cyan.500" color="cyan.300" fontSize="md" rows={5}
              />
              <IconButton aria-label="Copy" icon={<FaCopy />} size="xs" position="absolute" top={2} right={2} colorScheme="cyan" variant="ghost" onClick={handleCopy} />
            </Box>

            <Box>
              <Text fontSize="sm" color="gray.500" mb={4} textAlign="center" letterSpacing="wide">
                {t('share.uplink_label', 'INITIATE UPLINK VIA:')}
              </Text>
              
              {/* FIXED: High-visibility Social Tier */}
              <HStack spacing={10} justify="center" mb={6}>
                {[
                  { id: 'twitter', icon: FaTwitter, label: 'X/Twitter', color: '#1DA1F2' },
                  { id: 'linkedin', icon: FaLinkedin, label: 'LinkedIn', color: '#0077B5' },
                  { id: 'facebook', icon: FaFacebook, label: 'Facebook', color: '#4267B2' }
                ].map(p => (
                  <Tooltip key={p.id} label={p.label} hasArrow>
                    <VStack spacing={1} onClick={() => handleShare(p.id)} cursor="pointer" role="group">
                      <Icon as={p.icon} boxSize={7} color="whiteAlpha.900" transition="0.2s" _groupHover={{ color: p.color, transform: "scale(1.1)" }} />
                      <Text fontSize="10px" color="whiteAlpha.600">{p.label.split('/')[0]}</Text>
                    </VStack>
                  </Tooltip>
                ))}
              </HStack>

              <SimpleGrid columns={3} spacing={3}>
                <Button leftIcon={<FaReddit />} bg="#FF4500" color="white" size="sm" _hover={{ bg: "#FF5722" }} onClick={() => handleShare('reddit')}>Reddit</Button>
                <Button leftIcon={<FaQuora />} bg="#B92B27" color="white" size="sm" _hover={{ bg: "#CE332E" }} onClick={() => handleShare('quora')}>Quora</Button>
                <Button leftIcon={<FaEnvelope />} bg="whiteAlpha.200" color="white" size="sm" _hover={{ bg: "whiteAlpha.300" }} onClick={() => handleShare('email')}>Email</Button>
              </SimpleGrid>
            </Box>
          </VStack>
        </ModalBody>

        <ModalFooter borderTop="1px solid" borderColor="whiteAlpha.100" bg="blackAlpha.300">
           <Button onClick={onClose} variant="ghost" color="gray.400" _hover={{ color: "white" }}>
             {t('share.cancel', 'Cancel Uplink')}
           </Button>
        </ModalFooter>
      </ModalContent>
    </Modal>
  );
};