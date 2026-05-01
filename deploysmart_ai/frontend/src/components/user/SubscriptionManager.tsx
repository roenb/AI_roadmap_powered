import React, { useState } from 'react';
import { Box, VStack, Heading, Text, Switch, FormControl, FormLabel, Button, useToast, Divider } from '@chakra-ui/react';

export const SubscriptionManager = ({ userId }: { userId: number }) => {
  const [settings, setSettings] = useState({
      newsletter: true,
      marketing: false,
      unsubscribed: false
  });
  const toast = useToast();

  const handleToggle = (key: string) => {
      setSettings(prev => ({ ...prev, [key]: !prev[key as keyof typeof settings] }));
  };

  const handleUnsubscribeAll = async () => {
      // In prod: call API /api/v1/user/unsubscribe
      setSettings({ newsletter: false, marketing: false, unsubscribed: true });
      toast({ title: "Unsubscribed", description: "You have been removed from all lists.", status: "warning" });
  };

  return (
    <Box bg="gray.900" p={8} borderRadius="xl" border="1px solid" borderColor="gray.700" maxW="lg">
        <VStack spacing={6} align="start">
            <Heading size="md" color="white">Communication Preferences</Heading>
            
            <FormControl display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                    <FormLabel htmlFor="newsletter" color="gray.300" mb={0}>Weekly Forecast</FormLabel>
                    <Text fontSize="xs" color="gray.500">Job-specific AI risk updates.</Text>
                </Box>
                <Switch id="newsletter" colorScheme="cyan" isChecked={settings.newsletter} onChange={() => handleToggle('newsletter')} isDisabled={settings.unsubscribed} />
            </FormControl>

            <FormControl display="flex" alignItems="center" justifyContent="space-between">
                <Box>
                    <FormLabel htmlFor="marketing" color="gray.300" mb={0}>Partner Offers</FormLabel>
                    <Text fontSize="xs" color="gray.500">Upskilling courses and tool discounts.</Text>
                </Box>
                <Switch id="marketing" colorScheme="cyan" isChecked={settings.marketing} onChange={() => handleToggle('marketing')} isDisabled={settings.unsubscribed} />
            </FormControl>

            <Divider borderColor="gray.700" />
            
            <Button 
                variant="ghost" 
                colorScheme="red" 
                size="sm" 
                w="full" 
                onClick={handleUnsubscribeAll}
                isDisabled={settings.unsubscribed}
            >
                UNSUBSCRIBE FROM ALL
            </Button>
        </VStack>
    </Box>
  );
};