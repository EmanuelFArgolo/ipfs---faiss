"""IPFS monitoring and content retrieval"""
import logging
import asyncio
import json
import requests
from typing import Optional, Callable
from datetime import datetime

logger = logging.getLogger(__name__)


class IPFSMonitor:
    """Monitor IPFS network for new content"""
    
    def __init__(self, api_url: str, pubsub_topic: str, poll_interval: int = 30):
        """
        Initialize IPFS monitor
        
        Args:
            api_url: IPFS API URL (e.g., http://localhost:5001)
            pubsub_topic: PubSub topic to monitor
            poll_interval: Polling interval in seconds
        """
        self.api_url = api_url.rstrip("/")
        self.pubsub_topic = pubsub_topic
        self.poll_interval = poll_interval
        self.is_running = False
    
    def check_connection(self) -> bool:
        """Check if IPFS daemon is accessible"""
        try:
            response = requests.post(
                f"{self.api_url}/api/v0/version",
                timeout=5
            )
            if response.status_code == 200:
                version = response.json()
                logger.info(f"Connected to IPFS version: {version.get('Version')}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to connect to IPFS: {e}")
            return False
    
    def get_content(self, cid: str) -> Optional[bytes]:
        """
        Retrieve content from IPFS by CID
        
        Args:
            cid: Content identifier
        
        Returns:
            File content as bytes, or None if failed
        """
        try:
            response = requests.post(
                f"{self.api_url}/api/v0/cat",
                params={"arg": cid},
                timeout=60
            )
            if response.status_code == 200:
                logger.info(f"Retrieved content for CID: {cid} ({len(response.content)} bytes)")
                return response.content
            else:
                logger.error(f"Failed to get content for {cid}: {response.status_code}")
                return None
        except Exception as e:
            logger.error(f"Error retrieving CID {cid}: {e}")
            return None
    
    def publish_cid(self, cid: str, filename: str = "") -> bool:
        """
        Publish a CID to the PubSub topic
        
        Args:
            cid: Content identifier
            filename: Optional filename
        
        Returns:
            True if successful
        """
        try:
            message = json.dumps({
                "cid": cid,
                "filename": filename,
                "timestamp": datetime.utcnow().isoformat()
            })
            
            response = requests.post(
                f"{self.api_url}/api/v0/pubsub/pub",
                params={
                    "arg": self.pubsub_topic,
                    "arg": message
                },
                timeout=10
            )
            
            if response.status_code == 200:
                logger.info(f"Published CID {cid} to topic {self.pubsub_topic}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error publishing CID: {e}")
            return False
    
    async def subscribe_and_process(self, callback: Callable[[str, str], None]):
        """
        Subscribe to PubSub topic and process incoming CIDs
        
        Args:
            callback: Function to call with (cid, filename) when new content arrives
        """
        self.is_running = True
        logger.info(f"Starting PubSub subscription to topic: {self.pubsub_topic}")
        
        while self.is_running:
            try:
                # Use streaming to listen for messages
                response = requests.post(
                    f"{self.api_url}/api/v0/pubsub/sub",
                    params={"arg": self.pubsub_topic},
                    stream=True,
                    timeout=None
                )
                
                for line in response.iter_lines():
                    if not self.is_running:
                        break
                    
                    if line:
                        try:
                            data = json.loads(line.decode("utf-8"))
                            
                            # Decode the message
                            if "data" in data:
                                import base64
                                message_bytes = base64.b64decode(data["data"])
                                message = json.loads(message_bytes.decode("utf-8"))
                                
                                cid = message.get("cid")
                                filename = message.get("filename", "")
                                
                                if cid:
                                    logger.info(f"Received CID from PubSub: {cid}")
                                    # Call the callback in a non-blocking way
                                    asyncio.create_task(
                                        self._process_callback(callback, cid, filename)
                                    )
                        except Exception as e:
                            logger.error(f"Error parsing PubSub message: {e}")
                
            except requests.exceptions.RequestException as e:
                logger.error(f"PubSub connection error: {e}")
                if self.is_running:
                    logger.info(f"Reconnecting in {self.poll_interval} seconds...")
                    await asyncio.sleep(self.poll_interval)
            except Exception as e:
                logger.error(f"Unexpected error in PubSub: {e}")
                await asyncio.sleep(self.poll_interval)
    
    async def _process_callback(self, callback: Callable, cid: str, filename: str):
        """Process callback in async context"""
        try:
            if asyncio.iscoroutinefunction(callback):
                await callback(cid, filename)
            else:
                await asyncio.to_thread(callback, cid, filename)
        except Exception as e:
            logger.error(f"Error in callback for CID {cid}: {e}")
    
    def stop(self):
        """Stop monitoring"""
        self.is_running = False
        logger.info("Stopping IPFS monitor")
